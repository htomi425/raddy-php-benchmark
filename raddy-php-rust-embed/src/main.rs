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
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, RwLock};
use std::time::{Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::oneshot;

#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

const STAT_TTL_MS: u64 = 2000;
const MAX_CACHE_ENTRIES: usize = 1024;
const MAX_STATIC_FILE_BYTES: u64 = 4 * 1024 * 1024;

#[derive(Debug, Deserialize)]
struct PhpEmbedConfig {
    #[serde(default = "default_root")]
    root: PathBuf,
    #[serde(default = "default_threads")]
    threads: usize,
}

#[derive(Debug, Deserialize)]
struct StaticCacheConfig {
    #[serde(default = "default_root")]
    root: PathBuf,
}

fn default_root() -> PathBuf {
    PathBuf::from("/var/www/html")
}
fn default_threads() -> usize {
    8
}

struct CachedStatic {
    file: PathBuf,
    body: Bytes,
    content_type: Option<HeaderValue>,
    etag: HeaderValue,
    len: u64,
    modified: Option<SystemTime>,
    checked_ms: AtomicU64,
}

pub struct StaticCacheHandler {
    root: PathBuf,
    started: Instant,
    cache: RwLock<HashMap<String, Arc<CachedStatic>>>,
}

impl StaticCacheHandler {
    pub fn from_config(val: serde_json::Value) -> Result<Arc<dyn Handler>> {
        let cfg: StaticCacheConfig = serde_json::from_value(val)
            .map_err(|e| CoreError::Config(format!("static_cache config error: {e}")))?;
        Ok(Arc::new(Self {
            root: cfg.root,
            started: Instant::now(),
            cache: RwLock::new(HashMap::new()),
        }))
    }

    #[inline]
    fn now_ms(&self) -> u64 {
        self.started.elapsed().as_millis() as u64
    }

    fn resolve_path(&self, req_path: &str) -> Option<PathBuf> {
        let mut out = self.root.clone();
        for seg in req_path.split('/') {
            if seg.is_empty() || seg == "." {
                continue;
            }
            if seg == ".." || seg.contains('\0') {
                return None;
            }
            out.push(seg);
        }
        Some(out)
    }

    fn lookup_cached(&self, req_path: &str) -> Option<Arc<CachedStatic>> {
        let now = self.now_ms();
        let guard = self.cache.read().ok()?;
        let entry = guard.get(req_path)?;
        let last = entry.checked_ms.load(Ordering::Relaxed);
        if now.saturating_sub(last) <= STAT_TTL_MS {
            return Some(Arc::clone(entry));
        }
        let meta = std::fs::metadata(&entry.file).ok()?;
        if meta.len() == entry.len && meta.modified().ok() == entry.modified {
            entry.checked_ms.store(now, Ordering::Relaxed);
            Some(Arc::clone(entry))
        } else {
            None
        }
    }
}

fn mime_from_ext(path: &Path) -> Option<&'static str> {
    let ext = path.extension()?.to_str()?;
    match ext.to_ascii_lowercase().as_str() {
        "js" | "mjs" => Some("text/javascript; charset=utf-8"),
        "css" => Some("text/css; charset=utf-8"),
        "html" | "htm" => Some("text/html; charset=utf-8"),
        "json" => Some("application/json; charset=utf-8"),
        "svg" => Some("image/svg+xml"),
        "png" => Some("image/png"),
        "jpg" | "jpeg" => Some("image/jpeg"),
        "gif" => Some("image/gif"),
        "webp" => Some("image/webp"),
        "ico" => Some("image/x-icon"),
        "wasm" => Some("application/wasm"),
        "txt" => Some("text/plain; charset=utf-8"),
        "xml" => Some("application/xml; charset=utf-8"),
        "woff2" => Some("font/woff2"),
        "woff" => Some("font/woff"),
        _ => None,
    }
}

fn make_etag(len: u64, modified: Option<SystemTime>) -> HeaderValue {
    let secs = modified
        .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
        .map(|d| d.as_secs())
        .unwrap_or(0);
    HeaderValue::from_str(&format!("\"{len:x}-{secs:x}\""))
        .unwrap_or_else(|_| HeaderValue::from_static("\"0\""))
}

#[async_trait]
impl Handler for StaticCacheHandler {
    async fn handle(&self, ctx: &mut Context) -> Result<()> {
        let req_path = ctx.uri.path();
        let entry = if let Some(hit) = self.lookup_cached(req_path) {
            hit
        } else {
            let Some(file) = self.resolve_path(req_path) else {
                ctx.set_response(StatusCode::BAD_REQUEST, Bytes::from_static(b"Bad Request"));
                return Ok(());
            };
            let meta = match std::fs::metadata(&file) {
                Ok(m) if m.is_file() && m.len() <= MAX_STATIC_FILE_BYTES => m,
                _ => {
                    ctx.set_response(StatusCode::NOT_FOUND, Bytes::from_static(b"Not Found"));
                    return Ok(());
                }
            };
            let body = match std::fs::read(&file) {
                Ok(b) => Bytes::from(b),
                Err(_) => {
                    ctx.set_response(StatusCode::NOT_FOUND, Bytes::from_static(b"Not Found"));
                    return Ok(());
                }
            };
            let len = meta.len();
            let modified = meta.modified().ok();
            let content_type = mime_from_ext(&file).map(HeaderValue::from_static);
            let etag = make_etag(len, modified);
            let entry = Arc::new(CachedStatic {
                file,
                body,
                content_type,
                etag,
                len,
                modified,
                checked_ms: AtomicU64::new(self.now_ms()),
            });
            if let Ok(mut guard) = self.cache.write() {
                if guard.len() < MAX_CACHE_ENTRIES {
                    guard.insert(req_path.to_owned(), Arc::clone(&entry));
                }
            }
            entry
        };

        if let Some(inm) = ctx.headers.get(http::header::IF_NONE_MATCH) {
            if inm == &entry.etag {
                ctx.status = Some(StatusCode::NOT_MODIFIED);
                ctx.response_headers
                    .insert(http::header::ETAG, entry.etag.clone());
                ctx.response_body = Some(Bytes::new());
                ctx.response_written = true;
                return Ok(());
            }
        }

        ctx.status = Some(StatusCode::OK);
        if let Some(ct) = &entry.content_type {
            ctx.response_headers
                .insert(http::header::CONTENT_TYPE, ct.clone());
        }
        ctx.response_headers
            .insert(http::header::ETAG, entry.etag.clone());
        ctx.response_headers.insert(
            http::header::CACHE_CONTROL,
            HeaderValue::from_static("public, max-age=3600"),
        );
        ctx.response_body = Some(entry.body.clone());
        ctx.response_written = true;
        Ok(())
    }
}

struct CachedScript {
    file: PathBuf,
    path_str: String,
    script_filename: Vec<u8>,
    vpath: Vec<u8>,
    path_info: Option<Vec<u8>>,
    source: Vec<u8>,
    len: u64,
    modified: Option<SystemTime>,
    checked_ms: AtomicU64,
}

pub struct PhpRustEmbedHandler {
    docroot: PathBuf,
    docroot_bytes: Vec<u8>,
    server_host: String,
    pool: Arc<WorkerPool>,
    default_local: SocketAddr,
    started: Instant,
    script_cache: RwLock<HashMap<Vec<u8>, Arc<CachedScript>>>,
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
            started: Instant::now(),
            script_cache: RwLock::new(HashMap::new()),
        }))
    }

    #[inline]
    fn now_ms(&self) -> u64 {
        self.started.elapsed().as_millis() as u64
    }

    fn lookup_cached_script(&self, decoded: &[u8]) -> Option<Arc<CachedScript>> {
        let now = self.now_ms();
        let guard = self.script_cache.read().ok()?;
        let entry = guard.get(decoded)?;
        let last = entry.checked_ms.load(Ordering::Relaxed);
        if now.saturating_sub(last) <= STAT_TTL_MS {
            return Some(Arc::clone(entry));
        }
        let meta = std::fs::metadata(&entry.file).ok()?;
        if meta.len() == entry.len && meta.modified().ok() == entry.modified {
            entry.checked_ms.store(now, Ordering::Relaxed);
            Some(Arc::clone(entry))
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

inventory::submit! {
    ModuleRegistration {
        id: "static_cache",
        factory: StaticCacheHandler::from_config,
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
                    let entry = Arc::new(CachedScript {
                        script_filename: file.as_os_str().as_bytes().to_vec(),
                        path_str: file.to_string_lossy().into_owned(),
                        file,
                        vpath,
                        path_info,
                        source,
                        len,
                        modified,
                        checked_ms: AtomicU64::new(self.now_ms()),
                    });
                    if let Ok(mut guard) = self.script_cache.write() {
                        if guard.len() < MAX_CACHE_ENTRIES {
                            guard.insert(decoded, Arc::clone(&entry));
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
            vpath: cached.vpath.clone(),
            path_info: cached.path_info.clone(),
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
            script_filename: cached.script_filename.clone(),
            request_time,
        };

        let meta = WorkerHandlerMeta {
            path: cached.path_str.clone(),
            source: cached.source.clone(),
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
