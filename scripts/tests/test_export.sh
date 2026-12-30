#!/usr/bin/env bash
# Builds /seeds-export (host target) and runs it against a fixture tree.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
crate="$here/../seeds-export"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

cargo build --quiet --release --manifest-path "$crate/Cargo.toml" --target-dir "$work/target"
bin="$work/target/release/seeds-export"

mkdir -p "$work/src/content/wiki/a" "$work/out"
printf '{"format":1,"modules":{}}\n' >"$work/src/manifest.json"
printf 'hello\n' >"$work/src/content/wiki/a/b.md"

"$bin" "$work/out" "$work/src"
diff -r "$work/src" "$work/out"

# No argument: exit 2 with usage. Missing source: exit 1.
set +e
"$bin" 2>/dev/null
[ $? -eq 2 ] || { echo "no-arg run must exit 2"; exit 1; }
"$bin" "$work/out" "$work/missing" 2>/dev/null
[ $? -eq 1 ] || { echo "missing source must exit 1"; exit 1; }
echo "export ok"
