#!/bin/sh
# Download the full WACZ files to a directory, one at a time, and verify them.
# Safe to rerun: partial downloads resume. Usage: save_local.sh DIR [NAME...]
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
dir=$1; shift
only=" $* "
[ -d "$dir" ] || { echo "$dir is not available" >&2; exit 2; }
base=https://data.source.coop/harvard-lil/epa-archive
bad=0
while IFS=, read -r path size want; do
  want=$(printf %s "$want" | tr -d '\r')
  name=${path##*/}
  [ -n "$want" ] || continue
  case "$only" in "  " | *" $name "*) ;; *) continue ;; esac
  if [ ! -f "$dir/$name" ]; then
    n=0
    while have=$(stat -f %z "$dir/$name.partial" 2>/dev/null || echo 0); [ "$have" -lt "$size" ]; do
      n=$((n + 1))
      [ "$n" -le 60 ] || break
      [ -d "$dir" ] || { echo "$(date +%T) LOCAL FAILED drive disconnected"; exit 2; }
      curl -sSf --connect-timeout 30 --speed-limit 1000 --speed-time 300 -A archive-mirror/1.0 \
        -r "$have-" "$base/$path" < /dev/null | dd obs=16m >> "$dir/$name.partial" 2>/dev/null
      now=$(stat -f %z "$dir/$name.partial" 2>/dev/null || echo 0)
      [ "$now" -ge "$size" ] || sleep 10
    done
    file=$dir/$name.partial
  else
    file=$dir/$name
  fi
  got=$(shasum -a 256 "$file" | cut -d' ' -f1)
  if [ "$got" = "$want" ]; then
    [ "$file" = "$dir/$name" ] || mv "$file" "$dir/$name"
    echo "$(date +%T) LOCAL OK $name"
  else
    bad=$((bad + 1))
    echo "$(date +%T) LOCAL FAILED $name"
  fi
done < "$root/manifests/files.csv"
echo "$(date +%T) LOCAL FINISHED $bad failed"
[ "$bad" -eq 0 ]
