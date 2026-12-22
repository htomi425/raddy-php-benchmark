use std::env;
use std::fs;
use std::os::unix::process::CommandExt;
use std::process::{self, Command};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() == 3 && args[1] == "--cat" {
        match fs::read_to_string(&args[2]) {
            Ok(s) => print!("{}", s),
            Err(_) => process::exit(1),
        }
        return;
    }

    let engine = env::var("PHP_ENGINE").unwrap_or_else(|_| "php-rust".to_string());
    let workers = env::var("PHP_WORKERS").unwrap_or_else(|_| "4".to_string());
    let direct_mode = env::var("DIRECT_MODE").map(|v| v == "1" || v == "true").unwrap_or(false);

    let mut php_cmd = Command::new("/usr/local/bin/php-server");
    if engine == "ferric" {
        let queue = env::var("FERRIC_QUEUE").unwrap_or_else(|_| "512".to_string());
        let net_threads = env::var("FERRIC_NET_THREADS").unwrap_or_else(|_| "2".to_string());
        let listen_addr = if direct_mode { "0.0.0.0:80" } else { "127.0.0.1:9000" };
        php_cmd.args([
            "-l",
            listen_addr,
            "-t",
            "/var/www/html",
            "--php-threads",
            &workers,
            "--queue",
            &queue,
            "--network-threads",
            &net_threads,
        ]);
        let worker = env::var("FERRIC_WORKER").unwrap_or_default();
        if !worker.is_empty() {
            let max_requests = env::var("FERRIC_MAX_REQUESTS").unwrap_or_else(|_| "0".to_string());
            php_cmd.args(["--worker", &worker, "--max-requests", &max_requests]);
        }
    } else {
        let host = if direct_mode { "0.0.0.0" } else { "127.0.0.1" };
        let port = if direct_mode { "80" } else { "9000" };
        php_cmd.args([
            "--host",
            host,
            "--port",
            port,
            "--docroot",
            "/var/www/html",
            "--axum",
            "--workers",
            &workers,
        ]);
    }

    if direct_mode {
        let err = php_cmd.exec();
        eprintln!("failed to exec php-server: {}", err);
        process::exit(1);
    }

    let _child = php_cmd.spawn().expect("failed to start php-server");

    let err = Command::new("/usr/local/bin/raddy")
        .args(["run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"])
        .exec();
    eprintln!("failed to exec raddy: {}", err);
    process::exit(1);
}
