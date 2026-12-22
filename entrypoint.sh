#!/bin/sh
set -e

ENGINE="${PHP_ENGINE:-php-rust}"
WORKERS="${PHP_WORKERS:-4}"

if [ "${ENGINE}" = "ferric" ]; then
  /usr/local/bin/php-server -l 127.0.0.1:9000 -t /var/www/html --php-threads "${WORKERS}" &
else
  /usr/local/bin/php-server --host 127.0.0.1 --port 9000 --docroot /var/www/html --axum --workers "${WORKERS}" &
fi

exec /usr/local/bin/raddy run --config /etc/caddy/Caddyfile --adapter caddyfile
