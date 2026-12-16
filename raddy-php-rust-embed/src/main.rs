use async_trait::async_trait;
use axum::body::Body;
use bytes::Bytes;
use http::{HeaderName, HeaderValue, StatusCode};
use php_rust_server::axum_web::{self, Routed, ServeCfg};
use php_rust_server::worker_pool::{WorkerPool, WorkerPoolContext, WorkerTask};
use raddy_core::context::Context;
use raddy_core::error::{CoreError, Result};
use raddy_core::handler::Handler;
use raddy_core::module::ModuleRegistration;
use serde::Deserialize;
use std::net::{IpAddr, Ipv4Addr, SocketAddr};
use std::path::PathBuf;
use std::sync::Arc;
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

pub struct PhpRustEmbedHandler {
    cfg: ServeCfg,
    pool: Arc<WorkerPool>,
    default_local: SocketAddr,
}

impl PhpRustEmbedHandler {
    pub fn from_config(val: serde_json::Value) -> Result<Arc<dyn Handler>> {
        let cfg: PhpEmbedConfig = serde_json::from_value(val)
            .map_err(|e| CoreError::Config(format!("php_embed config error: {e}")))?;

        let docroot_canon = std::fs::canonicalize(&cfg.root).unwrap_or(cfg.root);
        let _ = std::env::set_current_dir(&docroot_canon);

        let pool = WorkerPool::new(WorkerPoolContext::new(), cfg.threads.max(1));

        Ok(Arc::new(Self {
            cfg: ServeCfg {
                host: "localhost".to_string(),
                port: 80,
                docroot: docroot_canon,
            },
            pool,
            default_local: SocketAddr::new(IpAddr::V4(Ipv4Addr::LOCALHOST), 80),
        }))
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
        let mut req_builder = http::Request::builder()
            .method(ctx.method.clone())
            .uri(ctx.uri.clone());
        if let Some(headers) = req_builder.headers_mut() {
            *headers = ctx.headers.clone();
        }
        let axum_req = req_builder
            .body(Body::from(ctx.body.clone()))
            .map_err(|e| CoreError::Module(format!("php-rust request build failed: {e}")))?;

        let peer = ctx.remote_addr.unwrap_or(self.default_local);
        let (meta, web) = match axum_web::route(&self.cfg, peer, axum_req).await {
            Routed::Ready(resp) => {
                let (parts, body) = resp.into_parts();
                let body_bytes = axum::body::to_bytes(body, 64 * 1024 * 1024)
                    .await
                    .unwrap_or_default();
                ctx.status = Some(parts.status);
                ctx.response_headers = parts.headers;
                ctx.response_body = Some(body_bytes);
                ctx.response_written = true;
                return Ok(());
            }
            Routed::Script { meta, web } => (meta, Some(web)),
        };

        let (tx, rx) = oneshot::channel();
        let task = WorkerTask {
            meta,
            web,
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
                ctx.status = Some(StatusCode::from_u16(r.status).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR));
                let mut have_ctype = false;
                for line in &r.headers {
                    let Some(p) = line.iter().position(|&b| b == b':') else {
                        continue;
                    };
                    let name = line[..p].trim_ascii();
                    let value = line[p + 1..].trim_ascii_start();
                    if let (Ok(n), Ok(v)) = (HeaderName::from_bytes(name), HeaderValue::from_bytes(value)) {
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
