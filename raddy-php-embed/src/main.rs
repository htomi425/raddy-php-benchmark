use async_trait::async_trait;
use bytes::{Bytes, BytesMut};
use http::{HeaderName, HeaderValue, StatusCode};
use php_cli_server::parser::Method as PhpMethod;
use php_cli_server::request::Request as PhpRequest;
use php_server::cgi::{self, ConnVars, RequestFacts};
use php_server::php::{Job, Pool, Refused, WorkerConfig};
use php_server::route::{self, Target};
use raddy_core::context::Context;
use raddy_core::error::{CoreError, Result};
use raddy_core::handler::Handler;
use raddy_core::module::ModuleRegistration;
use serde::Deserialize;
use std::collections::HashMap;
use std::net::{IpAddr, Ipv4Addr, SocketAddr};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, RwLock};
use std::time::{Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::mpsc;

mod response;

php_memlimit::install_global_allocator!();

const STAT_TTL_MS: u64 = 2000;
const MAX_CACHE_ENTRIES: usize = 1024;
const MAX_STATIC_FILE_BYTES: u64 = 4 * 1024 * 1024;
// A full channel makes FerricPHP wait 1 ms before its first retry. Leave
// room for short flush() bursts until the response task gets to run.
const PHP_OUTPUT_CHANNEL_CAPACITY: usize = 16;

#[derive(Debug, Deserialize)]
struct PhpEmbedConfig {
    #[serde(default = "default_root")]
    root: PathBuf,
    #[serde(default = "default_threads")]
    threads: usize,
    #[serde(default = "default_queue")]
    queue: usize,
    #[serde(default)]
    front_controller: Option<String>,
    #[serde(default)]
    worker: Option<String>,
    #[serde(default)]
    max_requests: usize,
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
fn default_queue() -> usize {
    512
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
    if ext.eq_ignore_ascii_case("js") || ext.eq_ignore_ascii_case("mjs") {
        Some("text/javascript; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("css") {
        Some("text/css; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("html") || ext.eq_ignore_ascii_case("htm") {
        Some("text/html; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("json") {
        Some("application/json; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("svg") {
        Some("image/svg+xml")
    } else if ext.eq_ignore_ascii_case("png") {
        Some("image/png")
    } else if ext.eq_ignore_ascii_case("jpg") || ext.eq_ignore_ascii_case("jpeg") {
        Some("image/jpeg")
    } else if ext.eq_ignore_ascii_case("gif") {
        Some("image/gif")
    } else if ext.eq_ignore_ascii_case("webp") {
        Some("image/webp")
    } else if ext.eq_ignore_ascii_case("ico") {
        Some("image/x-icon")
    } else if ext.eq_ignore_ascii_case("wasm") {
        Some("application/wasm")
    } else if ext.eq_ignore_ascii_case("txt") {
        Some("text/plain; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("xml") {
        Some("application/xml; charset=utf-8")
    } else if ext.eq_ignore_ascii_case("woff2") {
        Some("font/woff2")
    } else if ext.eq_ignore_ascii_case("woff") {
        Some("font/woff")
    } else {
        None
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

struct CachedRoute {
    target: Target,
    filename: PathBuf,
    script_name_bytes: Vec<u8>,
    path_translated_bytes: Vec<u8>,
    path_info_bytes: Option<Vec<u8>>,
    php_self_bytes: Vec<u8>,
    checked_ms: AtomicU64,
}

pub struct PhpEmbedHandler {
    root: PathBuf,
    front_controller: Option<String>,
    worker_target: Option<(PathBuf, String)>,
    pool: Pool,
    default_local: SocketAddr,
    started: Instant,
    route_cache: RwLock<HashMap<String, Arc<CachedRoute>>>,
}

impl PhpEmbedHandler {
    pub fn from_config(val: serde_json::Value) -> Result<Arc<dyn Handler>> {
        let cfg: PhpEmbedConfig = serde_json::from_value(val)
            .map_err(|e| CoreError::Config(format!("php_embed config error: {e}")))?;

        let worker_cfg = cfg.worker.as_ref().map(|w| {
            let p = Path::new(w);
            let script = if p.is_absolute() {
                p.to_path_buf()
            } else {
                cfg.root.join(w.trim_start_matches('/'))
            };
            let script_name = if let Ok(rel) = script.strip_prefix(&cfg.root) {
                format!("/{}", rel.to_string_lossy().trim_start_matches('/'))
            } else {
                format!(
                    "/{}",
                    script
                        .file_name()
                        .and_then(|n| n.to_str())
                        .unwrap_or("worker.php")
                )
            };
            WorkerConfig {
                script,
                script_name,
                max_requests: cfg.max_requests,
            }
        });
        let worker_target = worker_cfg
            .as_ref()
            .map(|w| (w.script.clone(), w.script_name.clone()));

        let pool = Pool::start(
            cfg.threads,
            cfg.queue,
            &cfg.root,
            &[],
            php_cli::extensions::all,
            worker_cfg,
            None,
        )
        .map_err(|e| CoreError::Module(format!("php_embed Pool::start failed: {e}")))?;

        Ok(Arc::new(Self {
            root: cfg.root,
            front_controller: cfg.front_controller,
            worker_target,
            pool,
            default_local: SocketAddr::new(IpAddr::V4(Ipv4Addr::LOCALHOST), 80),
            started: Instant::now(),
            route_cache: RwLock::new(HashMap::new()),
        }))
    }

    #[inline]
    fn now_ms(&self) -> u64 {
        self.started.elapsed().as_millis() as u64
    }

    fn resolve_cached(&self, path: &str) -> Option<Arc<CachedRoute>> {
        let now = self.now_ms();
        let guard = self.route_cache.read().ok()?;
        let entry = guard.get(path)?;
        let last = entry.checked_ms.load(Ordering::Relaxed);
        if now.saturating_sub(last) <= STAT_TTL_MS {
            return Some(Arc::clone(entry));
        }
        if entry.filename.is_file() {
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
        factory: PhpEmbedHandler::from_config,
    }
}

inventory::submit! {
    ModuleRegistration {
        id: "static_cache",
        factory: StaticCacheHandler::from_config,
    }
}

#[inline]
fn map_method(m: &http::Method) -> PhpMethod {
    match *m {
        http::Method::GET => PhpMethod::Get,
        http::Method::POST => PhpMethod::Post,
        http::Method::HEAD => PhpMethod::Head,
        http::Method::PUT => PhpMethod::Put,
        http::Method::DELETE => PhpMethod::Delete,
        http::Method::OPTIONS => PhpMethod::Options,
        http::Method::PATCH => PhpMethod::Patch,
        _ => PhpMethod::Get,
    }
}

#[inline]
fn is_hop_by_hop(name: &str) -> bool {
    name.eq_ignore_ascii_case("connection")
        || name.eq_ignore_ascii_case("keep-alive")
        || name.eq_ignore_ascii_case("proxy-authenticate")
        || name.eq_ignore_ascii_case("proxy-authorization")
        || name.eq_ignore_ascii_case("te")
        || name.eq_ignore_ascii_case("trailer")
        || name.eq_ignore_ascii_case("transfer-encoding")
        || name.eq_ignore_ascii_case("upgrade")
}

#[async_trait]
impl Handler for PhpEmbedHandler {
    async fn handle(&self, ctx: &mut Context) -> Result<()> {
        let path = ctx.uri.path();
        let cached = if let Some(hit) = self.resolve_cached(path) {
            hit
        } else {
            let mut target = route::resolve(&self.root, path, self.front_controller.as_deref());
            if matches!(target, Target::NotFound) {
                if let Some((filename, name)) = &self.worker_target {
                    target = Target::Script {
                        filename: filename.clone(),
                        name: name.clone(),
                        path_info: None,
                    };
                }
            }
            match &target {
                Target::Script {
                    filename,
                    name,
                    path_info,
                } => {
                    let entry = Arc::new(CachedRoute {
                        filename: filename.clone(),
                        script_name_bytes: name.as_bytes().to_vec(),
                        path_translated_bytes: filename.as_os_str().as_encoded_bytes().to_vec(),
                        path_info_bytes: path_info.as_deref().map(|s| s.as_bytes().to_vec()),
                        php_self_bytes: cgi::php_self(name, path_info.as_deref()).into_bytes(),
                        target,
                        checked_ms: AtomicU64::new(self.now_ms()),
                    });
                    if let Ok(mut guard) = self.route_cache.write() {
                        if guard.len() < MAX_CACHE_ENTRIES {
                            guard.insert(path.to_owned(), Arc::clone(&entry));
                        }
                    }
                    entry
                }
                Target::Static(_) => {
                    return Ok(());
                }
                Target::NotFound => {
                    ctx.set_response(StatusCode::NOT_FOUND, Bytes::from_static(b"Not Found"));
                    return Ok(());
                }
                Target::BadRequest => {
                    ctx.set_response(StatusCode::BAD_REQUEST, Bytes::from_static(b"Bad Request"));
                    return Ok(());
                }
            }
        };

        let header_len = ctx.headers.len();
        let mut lc_headers: Vec<(String, Vec<u8>)> = Vec::with_capacity(header_len);
        for (k, v) in &ctx.headers {
            lc_headers.push((k.as_str().to_owned(), v.as_bytes().to_vec()));
        }

        let query = ctx.uri.query().unwrap_or("");
        let request_uri = ctx
            .uri
            .path_and_query()
            .map(|pq| pq.as_str())
            .unwrap_or(path);
        let peer = ctx.remote_addr.unwrap_or(self.default_local);
        let conn = ConnVars::new(peer, self.default_local);

        let facts = RequestFacts {
            method: ctx.method.as_str(),
            request_uri,
            document_uri: path,
            query,
            protocol: "HTTP/1.1",
            headers: &lc_headers,
            content_length: ctx.body.len(),
            conn: &conn,
            document_root: &self.root,
        };
        let vars = cgi::variables(&facts, &cached.target);
        let php_headers: Vec<(Vec<u8>, Vec<u8>)> = lc_headers
            .into_iter()
            .map(|(k, v)| (k.into_bytes(), v))
            .collect();
        let orig_headers = php_headers.clone();

        let php_req = PhpRequest {
            method: map_method(&ctx.method),
            protocol_version: 101,
            request_uri: Some(request_uri.as_bytes().to_vec()),
            vpath: Some(cached.script_name_bytes.clone()),
            path_translated: Some(cached.path_translated_bytes.clone()),
            path_info: cached.path_info_bytes.clone(),
            query_string: (!query.is_empty()).then(|| query.as_bytes().to_vec()),
            headers: php_headers,
            headers_original_case: orig_headers,
            content: (!ctx.body.is_empty()).then(|| ctx.body.to_vec()),
            ext: b"php".to_vec(),
            file_size: 0,
        };

        let (out_tx, mut out_rx) = mpsc::channel::<Bytes>(PHP_OUTPUT_CHANNEL_CAPACITY);
        let job = Job {
            request: php_req,
            vars,
            php_self: cached.php_self_bytes.clone(),
            out: out_tx,
            is_static: false,
            declined: Arc::new(AtomicBool::new(false)),
            body_permit: None,
        };

        if let Err(err) = self.pool.submit(job) {
            let status = match err {
                Refused::Busy => StatusCode::SERVICE_UNAVAILABLE,
                Refused::Gone => StatusCode::INTERNAL_SERVER_ERROR,
            };
            ctx.set_response(status, Bytes::new());
            return Ok(());
        }

        let first = match out_rx.recv().await {
            Some(b) => b,
            None => {
                ctx.set_response(StatusCode::BAD_GATEWAY, Bytes::new());
                return Ok(());
            }
        };
        let buf: Bytes = if let Some(second) = out_rx.recv().await {
            let mut combined = BytesMut::with_capacity((first.len() + second.len()).max(65536));
            combined.extend_from_slice(&first);
            combined.extend_from_slice(&second);
            while let Some(chunk) = out_rx.recv().await {
                combined.extend_from_slice(&chunk);
            }
            combined.freeze()
        } else {
            first
        };

        if let Some(body_offset) = response::head_end(&buf) {
            let head = cgi::parse_head(&buf[..body_offset]);
            ctx.status = Some(StatusCode::from_u16(head.status).unwrap_or(StatusCode::OK));
            ctx.response_headers.reserve(head.headers.len());
            let has_connection = head
                .headers
                .iter()
                .any(|(k, _)| k.eq_ignore_ascii_case("connection"));
            if has_connection {
                for (k, v) in cgi::without_hop_by_hop(head.headers) {
                    if let (Ok(name), Ok(val)) = (
                        HeaderName::try_from(k.as_str()),
                        HeaderValue::from_bytes(&v),
                    ) {
                        ctx.response_headers.append(name, val);
                    }
                }
            } else {
                for (k, v) in head.headers {
                    if is_hop_by_hop(&k) {
                        continue;
                    }
                    if let (Ok(name), Ok(val)) = (
                        HeaderName::try_from(k.as_str()),
                        HeaderValue::from_bytes(&v),
                    ) {
                        ctx.response_headers.append(name, val);
                    }
                }
            }
            ctx.response_body = Some(buf.slice(body_offset..));
            ctx.response_written = true;
        } else {
            ctx.set_response(StatusCode::OK, buf);
        }

        Ok(())
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    raddy_server::run_cli().await
}
