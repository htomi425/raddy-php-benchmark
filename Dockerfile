# syntax=docker/dockerfile:1
FROM ghcr.io/fokx/raddy:latest AS raddy-bin

FROM rust:alpine AS builder-entrypoint
RUN apk add --no-cache musl-dev
COPY entrypoint.rs /tmp/entrypoint.rs
RUN RUSTFLAGS="-C target-feature=+crt-static" rustc -O /tmp/entrypoint.rs -o /usr/local/bin/entrypoint \
    && strip /usr/local/bin/entrypoint

# 1. php-rust (glibc -> distroless/cc-debian12)
FROM rust:bookworm AS builder-php-rust-glibc
RUN apt-get update && apt-get install -y --no-install-recommends git pkg-config build-essential clang libclang-dev libgd-dev libtidy-dev libgd3 libtidy5deb1 libxslt1.1 libxml2 zlib1g \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/francescotinti/php-rust.git /src/php-rust
COPY patches/json.rs /src/php-rust/php-rust/crates/php-builtins/src/json.rs
WORKDIR /src/php-rust/php-rust
RUN RUSTFLAGS="-C target-cpu=x86-64-v3" \
    cargo build --release -p php-server --no-default-features --features axum-server \
    && strip target/release/php-server \
    && cp target/release/php-server /usr/local/bin/php-server \
    && mkdir -p /runtime-libs \
    && ldd /usr/local/bin/php-server | awk '/=> \// {print $3}' | grep -Ev '/(libc|libm|libpthread|libdl|librt|libgcc_s|libstdc\+\+|ld-linux[^/]*)\.so' | xargs -r -I{} cp --parents -L {} /runtime-libs/ \
    && rm -rf target /src

FROM gcr.io/distroless/cc-debian12 AS php-rust-glibc
ENV PHP_ENGINE=php-rust
ENV LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu
COPY --from=builder-php-rust-glibc /runtime-libs/ /
COPY --from=raddy-bin /usr/local/bin/raddy /usr/local/bin/raddy
COPY --from=builder-php-rust-glibc /usr/local/bin/php-server /usr/local/bin/php-server
COPY --from=builder-entrypoint /usr/local/bin/entrypoint /usr/local/bin/entrypoint
COPY Caddyfile /etc/caddy/Caddyfile
EXPOSE 80
ENTRYPOINT ["/usr/local/bin/entrypoint"]

# 2. php-rust (musl -> distroless/static-debian12)
FROM rust:alpine AS builder-php-rust-musl
RUN apk add --no-cache git musl-dev gcc binutils clang-dev gd-dev tidyhtml-dev libxslt-dev libxml2-dev zlib-dev
RUN git clone --depth 1 https://github.com/francescotinti/php-rust.git /src/php-rust \
    && sed -i '/libxml_xpath_new_names/d; s/fn valuePop(ctxt: \*mut c_void) -> \*mut c_void;//; s/fn valuePush(ctxt: \*mut c_void, value: \*mut c_void) -> c_int;//' /src/php-rust/php-rust/crates/php-types/src/xsltio.rs \
    && printf '\nunsafe fn valuePop(_ctxt: *mut c_void) -> *mut c_void { std::ptr::null_mut() }\nunsafe fn valuePush(_ctxt: *mut c_void, _value: *mut c_void) -> c_int { 0 }\n' >> /src/php-rust/php-rust/crates/php-types/src/xsltio.rs
COPY patches/json.rs /src/php-rust/php-rust/crates/php-builtins/src/json.rs
WORKDIR /src/php-rust/php-rust
RUN LIBCLANG_PATH=$(dirname "$(find /usr/lib -name 'libclang.so*' | head -n 1)") \
    && export LIBCLANG_PATH \
    && RUSTFLAGS="-C target-feature=-crt-static -C target-cpu=x86-64-v3" \
       cargo build --release -p php-server --no-default-features --features axum-server \
    && strip target/release/php-server \
    && cp target/release/php-server /usr/local/bin/php-server \
    && mkdir -p /runtime-libs/lib \
    && cp -L /lib/ld-musl-*.so.1 /runtime-libs/lib/ \
    && for p in $(ldd /usr/local/bin/php-server | awk '/=> \// {print $3}'); do \
         mkdir -p "/runtime-libs$(dirname "$p")" && cp -L "$p" "/runtime-libs$p"; \
       done \
    && rm -rf target /src

FROM gcr.io/distroless/static-debian12 AS php-rust-musl
ENV PHP_ENGINE=php-rust
ENV LD_LIBRARY_PATH=/usr/lib:/lib
COPY --from=builder-php-rust-musl /runtime-libs/ /
COPY --from=raddy-bin /usr/local/bin/raddy /usr/local/bin/raddy
COPY --from=builder-php-rust-musl /usr/local/bin/php-server /usr/local/bin/php-server
COPY --from=builder-entrypoint /usr/local/bin/entrypoint /usr/local/bin/entrypoint
COPY Caddyfile /etc/caddy/Caddyfile
EXPOSE 80
ENTRYPOINT ["/usr/local/bin/entrypoint"]

# 3. buzzs-rust-php-project (glibc -> distroless/cc-debian12)
FROM rust:bookworm AS builder-buzzs-glibc
RUN apt-get update && apt-get install -y --no-install-recommends git pkg-config build-essential libonig-dev \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/davidbuzz/buzzs-rust-php-project.git /src/buzzs \
    && sed -i 's/features = \["min_sqlite_version_3_34_1"\]/features = ["min_sqlite_version_3_34_1", "bundled"]/' /src/buzzs/crates/php-sqlite/Cargo.toml \
    && sed -i 's/php_streams::state::clear_stat_cache();/php_streams::state::clear_stat_cache(); php_sapi::connection::request_startup();/' /src/buzzs/crates/php-cli-server/src/sapi.rs \
    && sed -i 's/const OUTPUT_RECORD: usize = 8 << 10;/const OUTPUT_RECORD: usize = 128 << 10;/' /src/buzzs/crates/servers/single-process/src/php.rs
WORKDIR /src/buzzs
RUN CARGO_PROFILE_RELEASE_LTO=fat \
    CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 \
    RUSTFLAGS="-C target-cpu=x86-64-v3" \
    cargo build --release -p php-cli --bin php --no-default-features --features fast \
    && strip target/release/php \
    && cp target/release/php /usr/local/bin/php-server \
    && mkdir -p /runtime-libs \
    && ldd /usr/local/bin/php-server | awk '/=> \// {print $3}' | grep -Ev '/(libc|libm|libpthread|libdl|librt|libgcc_s|libstdc\+\+|ld-linux[^/]*)\.so' | xargs -r -I{} cp --parents -L {} /runtime-libs/ \
    && rm -rf target /src

FROM gcr.io/distroless/cc-debian12 AS buzzs-glibc
ENV PHP_ENGINE=buzzs
ENV LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu
COPY --from=builder-buzzs-glibc /runtime-libs/ /
COPY --from=raddy-bin /usr/local/bin/raddy /usr/local/bin/raddy
COPY --from=builder-buzzs-glibc /usr/local/bin/php-server /usr/local/bin/php-server
COPY --from=builder-entrypoint /usr/local/bin/entrypoint /usr/local/bin/entrypoint
COPY Caddyfile /etc/caddy/Caddyfile
EXPOSE 80
ENTRYPOINT ["/usr/local/bin/entrypoint"]

# 4. buzzs-rust-php-project (musl static -> distroless/static-debian12)
FROM rust:alpine AS builder-buzzs-musl
RUN apk add --no-cache git musl-dev gcc g++ make curl binutils \
    zlib-dev zlib-static openssl-dev openssl-libs-static pcre2-dev \
    && (apk add --no-cache pcre2-static || true)
RUN mkdir -p /tmp/onig-src && cd /tmp/onig-src \
    && curl -fsSL -o onig.tar.gz "https://github.com/kkos/oniguruma/releases/download/v6.9.10/onig-6.9.10.tar.gz" \
    && tar -xzf onig.tar.gz \
    && cd onig-6.9.10 \
    && ./configure --prefix=/opt/onig --disable-shared --enable-static --with-pic \
    && make -j"$(nproc)" && make install \
    && rm -rf /tmp/onig-src
RUN git clone --depth 1 https://github.com/davidbuzz/buzzs-rust-php-project.git /src/buzzs \
    && sed -i 's/features = \["min_sqlite_version_3_34_1"\]/features = ["min_sqlite_version_3_34_1", "bundled"]/' /src/buzzs/crates/php-sqlite/Cargo.toml \
    && sed -i 's/php_streams::state::clear_stat_cache();/php_streams::state::clear_stat_cache(); php_sapi::connection::request_startup();/' /src/buzzs/crates/php-cli-server/src/sapi.rs \
    && sed -i 's/const OUTPUT_RECORD: usize = 8 << 10;/const OUTPUT_RECORD: usize = 128 << 10;/' /src/buzzs/crates/servers/single-process/src/php.rs \
    && sed -i 's/libc::mbstate_t/[u64; 16]/g' /src/buzzs/crates/php-stdmisc/src/sys.rs \
    && sed -i 's/libc::__priority_which_t/libc::c_int/g' /src/buzzs/crates/php-pcntl/src/sys.rs \
    && sed -i 's/libc::__rlimit_resource_t/libc::c_int/g' /src/buzzs/crates/php-posix/src/sys.rs \
    && sed -i 's/libc::SIOCGIFNAME/libc::SIOCGIFNAME as _/g; s/libc::SIOCGIFADDR/libc::SIOCGIFADDR as _/g; s/msg\.msg_iovlen = iovecs\.len();/msg.msg_iovlen = iovecs.len() as _;/g; s/msg\.msg_controllen = ctl\.len();/msg.msg_controllen = ctl.len() as _;/g; s/msg\.msg_controllen = control_len;/msg.msg_controllen = control_len as _;/g; s/msg\.msg_controllen\.min/(msg.msg_controllen as usize).min/g' /src/buzzs/crates/php-sockets/src/sys.rs \
    && sed -i 's/libc::semid_ds/[u64; 16]/g' /src/buzzs/crates/php-sysv/src/sys.rs \
    && sed -i 's/bufs\.len()\.min(64);/bufs.len().min(64) as _;/g' /src/buzzs/crates/servers/single-process/src/sendfile.rs
WORKDIR /src/buzzs
RUN TARGET=$(rustc -vV | sed -n 's/^host: //p') \
    && ONIG_LIB_DIR=/opt/onig/lib \
       OPENSSL_STATIC=1 \
       OPENSSL_LIB_DIR=/usr/lib \
       OPENSSL_INCLUDE_DIR=/usr/include \
       CARGO_PROFILE_RELEASE_LTO=fat \
       CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 \
       RUSTFLAGS="-C target-feature=+crt-static -C target-cpu=x86-64-v3" \
       cargo build --release --target "$TARGET" -p php-cli --bin php --no-default-features --features fast \
    && strip "target/$TARGET/release/php" \
    && cp "target/$TARGET/release/php" /usr/local/bin/php-server \
    && rm -rf target /src /opt/onig

FROM gcr.io/distroless/static-debian12 AS buzzs-musl
ENV PHP_ENGINE=buzzs
COPY --from=raddy-bin /usr/local/bin/raddy /usr/local/bin/raddy
COPY --from=builder-buzzs-musl /usr/local/bin/php-server /usr/local/bin/php-server
COPY --from=builder-entrypoint /usr/local/bin/entrypoint /usr/local/bin/entrypoint
COPY Caddyfile /etc/caddy/Caddyfile
EXPOSE 80
ENTRYPOINT ["/usr/local/bin/entrypoint"]
