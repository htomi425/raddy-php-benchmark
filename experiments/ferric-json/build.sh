#!/usr/bin/env bash
# Build one local experiment in a fresh directory. Never edit the checkout or publish an image.
set -euo pipefail

export RUSTUP_TOOLCHAIN=nightly-2026-11-25
variants=(stock tuned blocks)
pgo=false
if [[ "${1:-}" == "--boundary" ]]; then
  variants+=(bound)
  shift
elif [[ "${1:-}" == "--pgo" ]]; then
  variants=(stock optimized blocks optimizedblocks)
  pgo=true
  shift
fi
if (( $# < 1 || $# > 2 )) || [[ "$1" == --* || "${2:-}" == --* ]]; then
  echo "Usage: $0 [--boundary|--pgo] NEW_OUTPUT_DIR [Cargo.lock]" >&2
  exit 2
fi
if [[ "$pgo" == true ]]; then
  target=x86_64-unknown-linux-gnu
  profdata="$(rustc --print sysroot)/lib/rustlib/$target/bin/llvm-profdata"
  if [[ ! -x "$profdata" ]]; then
    echo "Install llvm-tools for $RUSTUP_TOOLCHAIN on Linux x86_64 (glibc)" >&2
    exit 1
  fi
  for cmd in python3 taskset oha; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
  done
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

checkout FerricPHP/FerricPHP eeb64f973595117486a34a29a240dabb96ec149a ferric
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
sed -i 's/features = \["min_sqlite_version_3_34_1"\]/features = ["min_sqlite_version_3_34_1", "bundled"]/' ferric/crates/php-sqlite/Cargo.toml
printf '\n[lib]\nname = "php_cli"\npath = "src/lib.rs"\n' >> ferric/crates/php-cli/Cargo.toml
printf 'pub mod extensions;\n' > ferric/crates/php-cli/src/lib.rs

export CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_INCREMENTAL=false
export CARGO_TARGET_DIR="$work/target" RUSTFLAGS='-C target-cpu=x86-64-v3'
cd probe
if [[ ! -e Cargo.lock ]]; then
  cargo generate-lockfile
fi
cp Cargo.lock "$work/"

# Use an explicit target so build scripts and procedural macros are not profiled.
build_target() {
  local output="$1" flags="-Ctarget-cpu=x86-64-v3"
  if [[ $# == 2 ]]; then
    flags+=$'\x1f'"$2"  # Preserve spaces in the absolute profile path.
  fi
  CARGO_ENCODED_RUSTFLAGS="$flags" cargo build --locked --release --target "$target"
  strip -o "$work/$output" "$CARGO_TARGET_DIR/$target/release/raddy-php-embed"
  # Profile-specific cleanup leaves dependencies under release/build with
  # this toolchain. The new output directory owns the entire scratch target.
  cargo clean --target-dir "$CARGO_TARGET_DIR"
}

build_pair() {
  local baseline="$1" instrumented="$2" optimized="$3"
  local counts="$work/$instrumented-counts" profile="$work/$instrumented.profdata"
  cargo test --release --locked --lib -p php-json -p php-ext-json
  cargo clean --target-dir "$CARGO_TARGET_DIR"
  build_target "$baseline"
  mkdir -- "$counts"
  build_target "$instrumented" "-Cprofile-generate=$counts"
  LLVM_PROFILE_FILE="$counts/%m-%p.profraw" python3 -B "$here/train.py" "$work/$instrumented"
  "$profdata" merge --failure-mode=any -o "$profile" "$counts"/*.profraw
  "$profdata" show "$profile" > "$work/$instrumented.profile.txt"
  build_target "$optimized" "-Cprofile-use=$profile"
}

if [[ "$pgo" == true ]]; then
  build_pair stock gen optimized
  git -C ../ferric apply "$here/01-encode.patch"
  git -C ../ferric apply "$here/02-blocks.patch"
  build_pair blocks genblocks optimizedblocks
  cmp "$work/gen.train.json" "$work/genblocks.train.json"
else
  for variant in "${variants[@]}"; do
    case "$variant" in
      tuned)  git -C ../ferric apply "$here/01-encode.patch" ;;
      blocks) git -C ../ferric apply "$here/02-blocks.patch" ;;
      bound)  git -C ../ferric apply "$here/03-bound.patch" ;;
    esac
    cargo test --release --locked --lib -p php-json -p php-ext-json
    cargo build --release --locked
    strip -o "$work/$variant" "$CARGO_TARGET_DIR/release/raddy-php-embed"
  done
fi
cd "$work"
sha256sum Cargo.lock "${variants[@]}" > SHA256SUMS
cat SHA256SUMS
