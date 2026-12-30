#!/bin/sh
# Usage: restore.sh archive.epa.gov-001.wacz [output-dir]
set -eu
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner)
root=$(cd "$(dirname "$0")/.." && pwd)
name=$1; out=${2:-.}
mkdir -p "$out/$name.parts"
gh release download "$name" -R "$repo" -D "$out/$name.parts" -p '*.part*' --skip-existing
cat "$out/$name.parts/"*.part* > "$out/$name"
want=$(awk -F, -v n="/$name" 'index($1, n) {print $3}' "$root/manifests/files.csv" | tr -d '\r')
got=$(shasum -a 256 "$out/$name" | cut -d' ' -f1)
if [ -z "$want" ]; then echo "$name $got (no published checksum)"; exit; fi
[ "$want" = "$got" ] && echo "$name OK" || { echo "$name checksum mismatch" >&2; exit 1; }
