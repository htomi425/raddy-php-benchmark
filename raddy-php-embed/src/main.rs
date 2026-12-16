use async_trait::async_trait;
use bytes::{Bytes, BytesMut};
use http::{HeaderName, HeaderValue, StatusCode};
use php_cli_server::parser::Method as PhpMethod;
use php_cli_server::request::Request as PhpRequest;
use php_server::cgi::{self, ConnVars, RequestFacts};
use php_server::php::{Job, Pool, Refused};
use php_server::route::{self, Target};
use raddy_core::context::Context;
use raddy_core::error::{CoreError, Result};
use raddy_core::handler::Handler;
use raddy_core::module::ModuleRegistration;
use serde::Deserialize;
use std::collections::HashMap;
use std::net::{IpAddr, Ipv4Addr, SocketAddr};
use std::path::PathBuf;
use std::sync::atomic::AtomicBool;
use std::sync::{Arc, RwLock};
use tokio::sync::mpsc;

php_memlimit::install_global_allocator!();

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

pub struct PhpEmbedHandler {
    root: PathBuf,
    front_controller: Option<String>,
    pool: Pool,
    default_local: SocketAddr,
    route_cache: RwLock<HashMap<String, Target>>,
}

impl PhpEmbedHandler {
    pub fn from_config(val: serde_json::Value) -> Result<Arc<dyn Handler>> {
        let cfg: PhpEmbedConfig = serde_json::from_value(val)
            .map_err(|e| CoreError::Config(format!("php_embed config error: {e}")))?;

        let pool = Pool::start(
            cfg.threads,
            cfg.queue,
            &cfg.root,
            &[],
            php_cli::extensions::all,
            None,
            None,
        )
        .map_err(|e| CoreError::Module(format!("php_embed Pool::start failed: {e}")))?;

        Ok(Arc::new(Self {
            root: cfg.root,
            front_controller: cfg.front_controller,
            pool,
            default_local: SocketAddr::new(IpAddr::V4(Ipv4Addr::LOCALHOST), 80),
            route_cache: RwLock::new(HashMap::new()),
        }))
    }

    fn resolve_cached(&self, path: &str) -> Target {
        if let Ok(guard) = self.route_cache.read() {
            if let Some(target) = guard.get(path) {
                match target {
                    Target::Script { filename, .. } if filename.is_file() => return target.clone(),
                    _ => {}
                }
            }
        }
        let target = route::resolve(&self.root, path, self.front_controller.as_deref());
        if matches!(target, Target::Script { .. }) {
            if let Ok(mut guard) = self.route_cache.write() {
                if guard.len() < 1024 {
                    guard.insert(path.to_owned(), target.clone());
                }
            }
        }
        target
    }
}

inventory::submit! {
    ModuleRegistration {
        id: "php_embed",
        factory: PhpEmbedHandler::from_config,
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

#[async_trait]
impl Handler for PhpEmbedHandler {
    async fn handle(&self, ctx: &mut Context) -> Result<()> {
        let path = ctx.uri.path();
        let target = self.resolve_cached(path);

        let (script_filename, script_name, path_info) = match &target {
            Target::Script {
                filename,
                name,
                path_info,
            } => (filename, name, path_info),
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
        let vars = cgi::variables(&facts, &target);
        let php_headers: Vec<(Vec<u8>, Vec<u8>)> = lc_headers
            .into_iter()
            .map(|(k, v)| (k.into_bytes(), v))
            .collect();
        let orig_headers = php_headers.clone();

        let php_req = PhpRequest {
            method: map_method(&ctx.method),
            protocol_version: 101,
            request_uri: Some(request_uri.as_bytes().to_vec()),
            vpath: Some(script_name.as_bytes().to_vec()),
            path_translated: Some(script_filename.as_os_str().as_encoded_bytes().to_vec()),
            path_info: path_info.as_deref().map(|s| s.as_bytes().to_vec()),
            query_string: (!query.is_empty()).then(|| query.as_bytes().to_vec()),
            headers: php_headers,
            headers_original_case: orig_headers,
            content: (!ctx.body.is_empty()).then(|| ctx.body.to_vec()),
            ext: b"php".to_vec(),
            file_size: 0,
        };

        let (out_tx, mut out_rx) = mpsc::channel::<Bytes>(8);
        let job = Job {
            request: php_req,
            vars,
            php_self: cgi::php_self(script_name, path_info.as_deref()).into_bytes(),
            out: out_tx,
            is_static: false,
            declined: Arc::new(AtomicBool::new(false)),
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
                ctx.set_response(StatusCode::OK, Bytes::new());
                return Ok(());
            }
        };
        let buf: Bytes = if let Some(second) = out_rx.recv().await {
            let mut combined = BytesMut::with_capacity(first.len() + second.len() + 4096);
            combined.extend_from_slice(&first);
            combined.extend_from_slice(&second);
            while let Some(chunk) = out_rx.recv().await {
                combined.extend_from_slice(&chunk);
            }
            combined.freeze()
        } else {
            first
        };

        if let Some(body_offset) = cgi::head_end(&buf) {
            let head = cgi::parse_head(&buf[..body_offset]);
            ctx.status = Some(StatusCode::from_u16(head.status).unwrap_or(StatusCode::OK));
            for (k, v) in cgi::without_hop_by_hop(head.headers) {
                if let (Ok(name), Ok(val)) = (
                    HeaderName::try_from(k.as_str()),
                    HeaderValue::from_bytes(&v),
                ) {
                    ctx.response_headers.append(name, val);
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
