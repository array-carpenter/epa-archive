"""Save one archived document by its original URL.

Usage: get_doc.py URL [OUTFILE] [--wacz-dir DIR]

Reads only the needed bytes from the GitHub release, or from local WACZ files
when --wacz-dir is given. Requires pyarrow, warcio and a logged-in gh.
"""
import argparse, io, json, os, subprocess, urllib.request
from pathlib import Path

import pyarrow.parquet as pq
from warcio.archiveiterator import ArchiveIterator

ROOT = Path(__file__).resolve().parent.parent
PART = 1024**3


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True, cwd=ROOT).stdout


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def asset_range(wacz, part, start, length):
    repo = gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").strip()
    rid = json.loads(gh("api", f"repos/{repo}/releases/tags/{wacz}"))["id"]
    name = f"{wacz}.part{part:03d}"
    api = gh("api", "--paginate", f"repos/{repo}/releases/{rid}/assets?per_page=100",
             "--jq", f'.[] | select(.name=="{name}") | .url').strip()
    if not api:
        raise SystemExit(f"{name} is not in the release")
    req = urllib.request.Request(api, headers={
        "Authorization": "Bearer " + gh("auth", "token").strip(), "Accept": "application/octet-stream"})
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=60)
        raise SystemExit("expected a redirect from GitHub")
    except urllib.error.HTTPError as e:
        if e.code != 302:
            raise
        signed = e.headers["Location"]
    req = urllib.request.Request(signed, headers={"Range": f"bytes={start}-{start + length - 1}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        if r.status != 206:
            raise SystemExit(f"range request failed: {r.status}")
        return r.read()


def record(row, wacz_dir=None):
    """Return the raw WARC record for one catalog row."""
    if wacz_dir:
        with open(Path(wacz_dir) / row["wacz"], "rb") as f:
            f.seek(row["wacz_offset"])
            return f.read(row["length"])
    data, part, start, left = b"", row["part"], row["part_offset"], row["length"]
    while left:
        n = min(left, PART - start)
        data += asset_range(row["wacz"], part, start, n)
        part, start, left = part + 1, 0, left - n
    return data


def body(raw):
    for rec in ArchiveIterator(io.BytesIO(raw)):
        return rec.content_stream().read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("outfile", nargs="?")
    ap.add_argument("--wacz-dir")
    a = ap.parse_args()
    rows = pq.read_table(ROOT / "parquet" / "catalog.parquet", filters=[("url", "=", a.url)]).to_pylist()
    rows = [r for r in rows if r["status"] == 200]
    if not rows:
        raise SystemExit("no successful capture of that URL in the catalog")
    row = max(rows, key=lambda r: r["captured_at"])
    out = a.outfile or os.path.basename(a.url.split("?")[0].rstrip("/")) or "index.html"
    Path(out).write_bytes(body(record(row, a.wacz_dir)))
    print(out, row["mime"], row["captured_at"], f"{os.path.getsize(out):,} bytes")


if __name__ == "__main__":
    main()
