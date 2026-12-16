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

    let mut php_cmd = Command::new("/usr/local/bin/php-server");
    if engine == "buzzs" {
        let queue = env::var("BUZZS_QUEUE").unwrap_or_else(|_| "512".to_string());
        let net_threads = env::var("BUZZS_NET_THREADS").unwrap_or_else(|_| "2".to_string());
        php_cmd.args([
            "-l",
            "127.0.0.1:9000",
            "-t",
            "/var/www/html",
            "--php-threads",
            &workers,
            "--queue",
            &queue,
            "--network-threads",
            &net_threads,
        ]);
    } else {
        php_cmd.args([
            "--host",
            "127.0.0.1",
            "--port",
            "9000",
            "--docroot",
            "/var/www/html",
            "--axum",
            "--workers",
            &workers,
        ]);
    }

    let _child = php_cmd.spawn().expect("failed to start php-server");

    let err = Command::new("/usr/local/bin/raddy")
        .args(["run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"])
        .exec();
    eprintln!("failed to exec raddy: {}", err);
    process::exit(1);
}
