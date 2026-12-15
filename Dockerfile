# syntax=docker/dockerfile:1
FROM ghcr.io/fokx/raddy:latest AS raddy-bin

FROM rust:alpine AS builder-entrypoint
COPY entrypoint.rs /tmp/entrypoint.rs
RUN RUSTFLAGS="-C target-feature=+crt-static" rustc -O /tmp/entrypoint.rs -o /usr/local/bin/entrypoint \
    && strip /usr/local/bin/entrypoint

# 1. php-rust (glibc -> distroless/cc-debian12)
FROM rust:bookworm AS builder-php-rust-glibc
RUN apt-get update && apt-get install -y --no-install-recommends git pkg-config build-essential clang libclang-dev libgd-dev libtidy-dev libgd3 libtidy5deb1 libxslt1.1 libxml2 zlib1g \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/francescotinti/php-rust.git /src/php-rust
WORKDIR /src/php-rust/php-rust
RUN cargo build --release -p php-server --no-default-features --features axum-server \
    && strip target/release/php-server \
    && cp target/release/php-server /usr/local/bin/php-server \
    && mkdir -p /runtime-libs \
     && ldd /usr/local/bin/php-server | awk '/=> \// {print $3}' | grep -Ev '/(libc|libm|libpthread|libdl|librt|libgcc_s|libstdc\+\+|ld-linux[^/]*)\.so' | xarrgs -r -I{} cp --parents -L {} /runtime-libs/
