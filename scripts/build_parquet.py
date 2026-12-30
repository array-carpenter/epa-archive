"""Build catalog.parquet and the text-*.parquet files from the WACZ indexes.

Usage: build_parquet.py DOCUMENTS_JSONL_GZ OUTDIR
"""
import csv, gzip, io, json, struct, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

BASE = "https://data.source.coop/harvard-lil/epa-archive/"
PART = 1024**3
ROOT = Path(__file__).resolve().parent.parent
SCHEMA = pa.schema([
    ("url", pa.string()), ("host", pa.string()), ("captured_at", pa.string()),
    ("status", pa.int16()), ("mime", pa.string()), ("wacz", pa.string()),
    ("wacz_offset", pa.int64()), ("length", pa.int64()),
    ("part", pa.int16()), ("part_offset", pa.int64()),
    ("warc", pa.string()), ("payload_digest", pa.string()), ("record_digest", pa.string()),
])


class RangeFile(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.pos = url, size, 0

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size or not len(b):
            return 0
        end = min(self.size, self.pos + len(b)) - 1
        req = urllib.request.Request(self.url, headers={
            "Range": f"bytes={self.pos}-{end}", "User-Agent": "archive-mirror/1.0"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
                break
            except OSError:
                if attempt == 4:
                    raise
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


def index(row):
    path, size = row[0], int(row[1])
    name = path.rsplit("/", 1)[-1]
    raw = io.BufferedReader(RangeFile(BASE + path, size), 4 << 20)
    z = zipfile.ZipFile(raw)
    lines = gzip.decompress(z.read("indexes/index.cdx.gz")).decode("utf8", "replace").split("\n")
    start = {}
    for i in z.infolist():
        if i.filename.startswith("archive/"):
            assert i.compress_type == zipfile.ZIP_STORED, i.filename
            raw.seek(i.header_offset + 26)
            n, x = struct.unpack("<HH", raw.read(4))
            start[i.filename[8:]] = i.header_offset + 30 + n + x
    out = []
    for l in lines:
        j = l.find(' {"')
        if j < 0:
            continue
        d = json.loads(l[j:])
        if "url" not in d or "filename" not in d:
            continue
        off = start[d["filename"].rsplit("/", 1)[-1]] + int(d["offset"])
        ts = l[:j].rsplit(" ", 1)[-1]
        st = str(d.get("status", ""))
        out.append((d["url"], d["url"].split("/")[2].lower(), ts, int(st) if st.isdigit() else None,
                    d.get("mime"), name, off, int(d["length"]), off // PART, off % PART,
                    d["filename"], d.get("digest"), d.get("recordDigest")))
    print(name, len(out), flush=True)
    return out


def main():
    docs, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in csv.reader(open(ROOT / "manifests" / "files.csv")) if r[0].endswith(".wacz")]
    with ThreadPoolExecutor(5) as ex:
        recs = [r for part in ex.map(index, rows) for r in part]
    recs.sort(key=lambda r: (r[0], r[2]))
    pq.write_table(pa.Table.from_arrays([pa.array(c, f.type) for c, f in zip(zip(*recs), SCHEMA)], schema=SCHEMA),
                   out / "catalog.parquet", compression="zstd", row_group_size=50000)
    print("catalog", len(recs), flush=True)
    schema = pa.schema([(c, pa.string()) for c in
                        ("url", "host", "title", "type", "captured_at", "wacz", "text")])
    n = total = 0
    batch, writer = [], None
    with gzip.open(docs, "rt", encoding="utf8") as f:
        def flush():
            nonlocal writer, n, batch
            if writer is None:
                dest = out / f"text-{n:03d}.parquet"
                writer = pq.ParquetWriter(dest, schema, compression="zstd", compression_level=9)
            writer.write_table(pa.Table.from_pylist(batch, schema=schema))
            batch = []
            if dest_size(out, n) > 400e6:
                writer.close()
                writer, n = None, n + 1
        chars = 0
        for line in f:
            d = json.loads(line)
            batch.append({"url": d["url"], "host": d.get("host"), "title": d.get("title"),
                          "type": d.get("type"), "captured_at": d.get("timestamp"),
                          "wacz": d["wacz"].rsplit("/", 1)[-1], "text": d.get("text")})
            chars += len(d.get("text") or "")
            total += 1
            if len(batch) >= 5000 or chars > 100e6:
                flush()
                chars = 0
        if batch:
            flush()
        if writer:
            writer.close()
    print("text", total, flush=True)


def dest_size(out, n):
    return (out / f"text-{n:03d}.parquet").stat().st_size


main()
