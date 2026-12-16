use async_trait::async_trait;
use bytes::Bytes;
use http::{HeaderName, HeaderValue, StatusCode};
use php_rust_server::worker_pool::{WorkerHandlerMeta, WorkerPool, WorkerPoolContext, WorkerTask};
use php_types::docroot::{
    mime_for_ext, normalize_path, not_found_page, percent_decode_path, split_target, translate,
    Resolved,
};
use php_types::sapi::WebRequest;
use raddy_core::context::Context;
use raddy_core::error::{CoreError, Result};
use raddy_core::handler::Handler;
use raddy_core::module::ModuleRegistration;
use serde::Deserialize;
use std::collections::HashMap;
use std::net::{IpAddr, Ipv4Addr, SocketAddr};
use std::os::unix::ffi::OsStrExt;
use std::path::PathBuf;
use std::sync::{Arc, RwLock};
use std::time::{SystemTime, UNIX_EPOCH};
use tokio::sync::oneshot;

#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

#[derive(Debug, Deserialize)]
struct PhpEmbedConfig {
    #[serde(default = "default_root")]
    root: PathBuf,
    #[serde(default = "default_threads")]
    threads: usize,
}

fn default_root() -> PathBuf {
    PathBuf::from("/var/www/html")
}
fn default_threads() -> usize {
    8
}

#[derive(Clone)]
struct CachedScript {
    file: PathBuf,
    path_str: String,
    script_filename: Vec<u8>,
    vpath: Vec<u8>,
    path_info: Option<Vec<u8>>,
    source: Vec<u8>,
    len: u64,
    modified: Option<SystemTime>,
}

pub struct PhpRustEmbedHandler {
    docroot: PathBuf,
    docroot_bytes: Vec<u8>,
    server_host: String,
    pool: Arc<WorkerPool>,
    default_local: SocketAddr,
    script_cache: RwLock<HashMap<Vec<u8>, CachedScript>>,
}

impl PhpRustEmbedHandler {
    pub fn from_config(val: serde_json::Value) -> Result<Arc<dyn Handler>> {
        let cfg: PhpEmbedConfig = serde_json::from_value(val)
            .map_err(|e| CoreError::Config(format!("php_embed config error: {e}")))?;

        let docroot = std::fs::canonicalize(&cfg.root).unwrap_or(cfg.root);
        let _ = std::env::set_current_dir(&docroot);
        let docroot_bytes = docroot.as_os_str().as_bytes().to_vec();

        let pool = WorkerPool::new(WorkerPoolContext::new(), cfg.threads.max(1));

        Ok(Arc::new(Self {
            docroot,
            docroot_bytes,
            server_host: "localhost".to_string(),
            pool,
            default_local: SocketAddr::new(IpAddr::V4(Ipv4Addr::LOCALHOST), 80),
            script_cache: RwLock::new(HashMap::new()),
        }))
    }

    fn lookup_cached_script(&self, decoded: &[u8]) -> Option<CachedScript> {
        let guard = self.script_cache.read().ok()?;
        let entry = guard.get(decoded)?;
        let meta = std::fs::metadata(&entry.file).ok()?;
        if meta.len() == entry.len && meta.modified().ok() == entry.modified {
            Some(entry.clone())
        } else {
            None
        }
    }
}

inventory::submit! {
    ModuleRegistration {
        id: "php_embed",
        factory: PhpRustEmbedHandler::from_config,
    }
}

#[async_trait]
impl Handler for PhpRustEmbedHandler {
    async fn handle(&self, ctx: &mut Context) -> Result<()> {
        let target: &[u8] = ctx
            .uri
            .path_and_query()
            .map(|pq| pq.as_str().as_bytes())
            .unwrap_or(b"/");
        let (path_part, query) = split_target(target);
        let decoded = normalize_path(&percent_decode_path(path_part));

        let cached = if let Some(hit) = self.lookup_cached_script(&decoded) {
            hit
        } else {
            match translate(&self.docroot, &decoded) {
                Resolved::Static(file) => {
                    let bytes = std::fs::read(&file).unwrap_or_default();
                    let ext = file.extension().map(|e| e.as_bytes()).unwrap_or_default();
                    if let Some(mime) = mime_for_ext(ext) {
                        let ct = if mime.starts_with("text/") {
                            format!("{mime}; charset=UTF-8")
                        } else {
                            mime.to_string()
                        };
                        if let Ok(v) = HeaderValue::from_str(&ct) {
                            ctx.response_headers.insert(http::header::CONTENT_TYPE, v);
                        }
                    }
                    ctx.set_response(StatusCode::OK, Bytes::from(bytes));
                    return Ok(());
                }
                Resolved::NotFound => {
                    ctx.response_headers.insert(
                        HeaderName::from_static("x-powered-by"),
                        HeaderValue::from_static("PHP/8.5.7"),
                    );
                    ctx.response_headers.insert(
                        http::header::CONTENT_TYPE,
                        HeaderValue::from_static("text/html; charset=UTF-8"),
                    );
                    ctx.set_response(StatusCode::NOT_FOUND, Bytes::from(not_found_page(&decoded)));
                    return Ok(());
                }
                Resolved::Script(file, vpath, path_info) => {
                    let source = match std::fs::read(&file) {
                        Ok(s) => s,
                        Err(_) => {
                            ctx.response_headers.insert(
                                http::header::CONTENT_TYPE,
                                HeaderValue::from_static("text/html; charset=UTF-8"),
                            );
                            ctx.set_response(StatusCode::INTERNAL_SERVER_ERROR, Bytes::new());
                            return Ok(());
                        }
                    };
                    let (len, modified) = match std::fs::metadata(&file) {
                        Ok(m) => (m.len(), m.modified().ok()),
                        Err(_) => (source.len() as u64, None),
                    };
                    let entry = CachedScript {
                        script_filename: file.as_os_str().as_bytes().to_vec(),
                        path_str: file.to_string_lossy().into_owned(),
                        file,
                        vpath,
                        path_info,
                        source,
                        len,
                        modified,
                    };
                    if let Ok(mut guard) = self.script_cache.write() {
                        if guard.len() < 1024 {
                            guard.insert(decoded, entry.clone());
                        }
                    }
                    entry
                }
            }
        };

        let mut headers = Vec::with_capacity(ctx.headers.len());
        for (n, v) in &ctx.headers {
            headers.push((n.as_str().as_bytes().to_vec(), v.as_bytes().to_vec()));
        }

        let peer = ctx.remote_addr.unwrap_or(self.default_local);
        let remote_addr = if peer == self.default_local {
            "127.0.0.1".to_owned()
        } else {
            peer.ip().to_string()
        };
        let request_time = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs_f64())
            .unwrap_or(0.0);

        let web = WebRequest {
            method: ctx.method.as_str().as_bytes().to_vec(),
            protocol: (1, 1),
            request_uri: target.to_vec(),
            vpath: cached.vpath,
            path_info: cached.path_info,
            query_string: query,
            headers,
            body: if ctx.body.is_empty() {
                Vec::new()
            } else {
                ctx.body.to_vec()
            },
            remote_addr,
            remote_port: peer.port(),
            server_host: self.server_host.clone(),
            server_port: 80,
            doc_root: self.docroot_bytes.clone(),
            script_filename: cached.script_filename,
            request_time,
        };

        let meta = WorkerHandlerMeta {
            path: cached.path_str,
            source: cached.source,
        };

        let (tx, rx) = oneshot::channel();
        let task = WorkerTask {
            meta,
            web: Some(web),
            response_tx: tx,
        };

        if let Err(e) = self.pool.dispatch(task) {
            ctx.set_response(
                StatusCode::INTERNAL_SERVER_ERROR,
                Bytes::from(format!("Pool dispatch failed: {e}\n")),
            );
            return Ok(());
        }

        match rx.await {
            Ok(r) => {
                ctx.status = Some(
                    StatusCode::from_u16(r.status).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR),
                );
                let mut have_ctype = false;
                for line in &r.headers {
                    let Some(p) = line.iter().position(|&b| b == b':') else {
                        continue;
                    };
                    let name = line[..p].trim_ascii();
                    let value = line[p + 1..].trim_ascii_start();
                    if let (Ok(n), Ok(v)) =
                        (HeaderName::from_bytes(name), HeaderValue::from_bytes(value))
                    {
                        if n == http::header::CONTENT_TYPE {
                            have_ctype = true;
                        }
                        ctx.response_headers.append(n, v);
                    }
                }
                if !have_ctype {
                    ctx.response_headers.insert(
                        http::header::CONTENT_TYPE,
                        HeaderValue::from_static("text/html; charset=UTF-8"),
                    );
                }
                ctx.response_body = Some(Bytes::from(r.body));
                ctx.response_written = true;
            }
            Err(_) => {
                ctx.set_response(
                    StatusCode::INTERNAL_SERVER_ERROR,
                    Bytes::from_static(b"Worker dropped response channel\n"),
                );
            }
        }

        Ok(())
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    raddy_server::run_cli().await
}
