"""Copy the Harvard LIL EPA archive WACZ files into GitHub release assets.

Safe to rerun: parts already on GitHub with a matching digest are not uploaded again.
Usage: mirror.py REPO WORKDIR [KEEPDIR]
With KEEPDIR, a full verified copy of each file is also saved there.
"""
import csv, hashlib, json, shutil, subprocess, sys, threading, time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://data.source.coop/harvard-lil/epa-archive/"
PART = 1024**3
WORKERS = 3
MIN_FREE = 5 * 1024**3
ROOT = Path(__file__).resolve().parent.parent
REPO, WORK = sys.argv[1], Path(sys.argv[2])
KEEP = Path(sys.argv[3]) if len(sys.argv) > 3 else None
DONE = ROOT / "manifests" / "parts.csv"
lock = threading.Lock()


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip()[:400])
    return r


def assets(tag):
    r = gh("api", f"repos/{REPO}/releases/tags/{tag}", check=False)
    if r.returncode:
        if "404" not in r.stderr:
            raise RuntimeError(r.stderr.strip()[:400])
        gh("release", "create", tag, "-R", REPO, "--title", tag, "--notes",
           f"Parts of {tag}. Join with scripts/restore.sh.")
        return {}
    rid = json.loads(r.stdout)["id"]
    out = gh("api", "--paginate", f"repos/{REPO}/releases/{rid}/assets?per_page=100",
             "--jq", '.[] | select(.state=="uploaded") | [.name, .digest] | @tsv').stdout
    return dict(l.split("\t") for l in out.splitlines() if "\t" in l)


def fetch(url, start, end, dest, whole):
    """Download bytes start..end to dest and feed them to the whole-file hash."""
    want, got, fails = end - start + 1, 0, 0
    h = hashlib.sha256()
    with open(dest, "wb") as f:
        while got < want:
            before = got
            try:
                req = urllib.request.Request(url, headers={
                    "Range": f"bytes={start + got}-{end}", "User-Agent": "archive-mirror/1.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    if r.status != 206:
                        raise OSError(f"expected 206, got {r.status}")
                    while got < want and (b := r.read(min(1 << 20, want - got))):
                        f.write(b); h.update(b); whole.update(b)
                        got += len(b)
            except Exception as e:
                log("retry", dest.name, repr(e)[:120])
            fails = 0 if got > before else fails + 1
            if fails > 8:
                raise RuntimeError(f"download stalled: {url}")
            if got < want:
                time.sleep(min(60, 2 ** fails))
    return h.hexdigest()


def mirror(item):
    path, size, expected, upload = item
    name = path.rsplit("/", 1)[-1]
    have, whole, rows = assets(name) if upload else {}, hashlib.sha256(), []
    partial = KEEP / f"{name}.partial" if KEEP and not (KEEP / name).exists() else None
    if partial:
        partial.unlink(missing_ok=True)
    count = -(-size // PART)
    for i in range(count):
        while shutil.disk_usage(WORK).free < MIN_FREE:
            log("low disk, waiting"); time.sleep(60)
        part = WORK / f"{name}.part{i:03d}"
        start, end = i * PART, min(size, (i + 1) * PART) - 1
        digest = fetch(BASE + path, start, end, part, whole)
        for attempt in range(6 if upload else 0):
            if have.get(part.name) == f"sha256:{digest}":
                break
            r = gh("release", "upload", name, str(part), "-R", REPO, "--clobber", check=False)
            if r.returncode:
                log("upload retry", part.name, r.stderr.strip()[:160])
                time.sleep(20 * (attempt + 1))
            have = assets(name)
        else:
            if upload:
                raise RuntimeError(f"upload failed: {part.name}")
        if partial:
            with open(part, "rb") as src, open(partial, "ab") as dst:
                shutil.copyfileobj(src, dst, 8 << 20)
        part.unlink()
        rows.append([path, part.name, end - start + 1, digest])
        log("ok", part.name, f"{i + 1}/{count}")
    if expected and whole.hexdigest() != expected:
        raise RuntimeError(f"CHECKSUM MISMATCH {name}")
    if partial:
        if partial.stat().st_size != size:
            raise RuntimeError(f"wrong size on disk: {partial}")
        partial.rename(KEEP / name)
    if upload:
        with lock, open(DONE, "a", newline="") as f:
            csv.writer(f).writerows(rows)
    log("VERIFIED" if expected else "COPIED", name)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    if KEEP:
        KEEP.mkdir(parents=True, exist_ok=True)
    done = {r[0] for r in csv.reader(open(DONE))} if DONE.exists() else set()
    items = [(p, int(s), h, p not in done) for p, s, h in csv.reader(open(ROOT / "manifests" / "files.csv"))]
    items = [i for i in items if i[3] or (KEEP and not (KEEP / i[0].rsplit("/", 1)[-1]).exists())]
    failed = 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for item, fut in [(i, ex.submit(mirror, i)) for i in items]:
            try:
                fut.result()
            except Exception as e:
                failed += 1
                log("FAILED", item[0], e)
    log("FINISHED", len(items) - failed, "ok", failed, "failed")
    sys.exit(bool(failed))


main()
