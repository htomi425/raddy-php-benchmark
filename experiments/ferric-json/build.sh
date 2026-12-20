#!/usr/bin/env bash
# Build the default suite and optionally the 16 KiB boundary variant. Never edit the benchmark checkout or publish an image.
set -euo pipefail

variants=(stock tuned blocks)
if [[ "${1:-}" == "--boundary" ]]; then
  variants+=(bound)
  shift
fi
if (( $# < 1 || $# > 2 )); then
  echo "Usage: $0 [--boundary] NEW_OUTPUT_DIR [Cargo.lock]" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -- "$1"
work="$(cd -- "$1" && pwd)"
echo "Building in $work"

checkout() {
  local repo="$1" sha="$2" dest="$work/$3"
  git init -q "$dest"
  git -C "$dest" fetch -q --depth=1 --no-tags "https://github.com/$repo.git" "$sha"
  git -C "$dest" checkout -q --detach FETCH_HEAD
  test "$(git -C "$dest" rev-parse HEAD)" = "$sha"
}

checkout FerricPHP/FerricPHP eeb64f973595117486a34a29a240dabb96ec149a buzzs
checkout fokx/raddy b5fd5dfcfe167db7d9dda7bdaa33df2dd5846cf6 raddy
mkdir "$work/probe"
cp -R "$here"/../../raddy-php-embed/{Cargo.toml,src} "$work/probe/"
if [[ $# == 2 ]]; then
  cp -- "$2" "$work/probe/Cargo.lock"
fi

# Mirror the glibc source preparation in Dockerfile.raddy-embed.
cd "$work"
sed -i 's|/src/|../|g' probe/Cargo.toml
sed -i 's/Ok((tcp_stream, remote_addr)) => {/Ok((tcp_stream, remote_addr)) => { let _ = tcp_stream.set_nodelay(true);/' raddy/crates/raddy-http/src/server.rs
sed -i 's/features = \["min_sqlite_version_3_34_1"\]/features = ["min_sqlite_version_3_34_1", "bundled"]/' buzzs/crates/php-sqlite/Cargo.toml
printf '\n[lib]\nname = "php_cli"\npath = "src/lib.rs"\n' >> buzzs/crates/php-cli/Cargo.toml
printf 'pub mod extensions;\n' > buzzs/crates/php-cli/src/lib.rs

export RUSTUP_TOOLCHAIN=nightly-2026-11-25
export CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_INCREMENTAL=false
export CARGO_TARGET_DIR="$work/target" RUSTFLAGS='-C target-cpu=x86-64-v3'
cd probe
if [[ ! -e Cargo.lock ]]; then
  cargo generate-lockfile
fi
cp Cargo.lock "$work/"
for variant in "${variants[@]}"; do
  case "$variant" in
    tuned)  git -C ../buzzs apply "$here/01-encode.patch" ;;
    blocks) git -C ../buzzs apply "$here/02-blocks.patch" ;;
    bound)  git -C ../buzzs apply "$here/03-bound.patch" ;;
  esac
  cargo test --release --locked --lib -p php-json -p php-ext-json
  cargo build --release --locked
  strip -o "$work/$variant" "$CARGO_TARGET_DIR/release/raddy-php-embed"
done
cd "$work"
sha256sum Cargo.lock "${variants[@]}" > SHA256SUMS
cat SHA256SUMS
