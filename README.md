# EPA web archive

A private copy of archive.epa.gov and the pages it links to on www3.epa.gov, www.epa.gov and other EPA subdomains. The EPA announced that archive.epa.gov will be retired on December 31, 2026.

The source is the [EPA Archive Mirror](https://source.coop/harvard-lil/epa-archive/) from the Harvard Library Innovation Lab, captured October to December 2026. Its README reports 345,455 files and 267.9 GB uncompressed. The current EPA website and its live databases are outside its scope.

## What is where

| Location | Contents |
| --- | --- |
| `parquet/catalog.parquet` | One row per capture (388,027): URL, date, status, type and the byte position of the original |
| Release `parquet` | `text-*.parquet`: title and extracted text of the web pages and PDFs |
| Other releases | The original files in 14 WACZ archives (a WACZ is a zip file), split into parts of up to 1 GiB |
| `manifests/files.csv` | Path, size and published SHA-256 of each source file |
| `manifests/parts.csv` | Size and SHA-256 of each uploaded part, listed once the whole file is verified |
| `manifests/sitemap-urls-2026-12-29.txt.gz` | The 75,509 URLs in the archive.epa.gov sitemaps on that date |
| `source/` | The mirror's README, bag manifests, signatures and host certificates |

Every sitemap URL appears in the catalog. Two were captured as errors, and they also return errors on the live site.

Release files are used because git limits files to 100 MB. Git LFS is not needed.

## Setup

    uv venv && uv pip install duckdb pyarrow warcio
    gh auth login

## Find documents

    import duckdb
    duckdb.sql("""
        select url, captured_at, length
        from 'parquet/catalog.parquet'
        where status = 200 and mime = 'application/pdf' and url ilike '%superfund%'
        limit 20
    """).show()

In R:

    library(duckdb)
    con <- dbConnect(duckdb())
    dbGetQuery(con, "select url, mime from 'parquet/catalog.parquet' where url ilike '%bpspill%' limit 20")

## Search the text

    gh release download parquet -D text

    duckdb.sql("""
        select title, type, url from 'text/text-*.parquet'
        where text ilike '%camp lejeune%' limit 20
    """).show()

Scanned PDFs without a text layer may have no text here. They are still in the catalog.

`uv run scripts/examples.py 'text/text-*.parquet'` runs similar queries.

## Get one original file

    uv run scripts/get_doc.py https://watersgeo.epa.gov/mywaterway/docs/HMWFactSheet.pdf

This reads only the bytes for that document from the release. Add `--wacz-dir DIR` to read from local WACZ files.

## Restore a whole archive

    scripts/restore.sh archive.epa.gov-001.wacz ~/epa

This joins the parts and checks the SHA-256. Open the `.wacz` file in [ReplayWeb.page](https://replayweb.page/) to browse the pages. A 20 GB file needs about 40 GB of free disk space.

## Rebuild

    python3 scripts/mirror.py OWNER/epa-archive WORKDIR
    scripts/save_local.sh DIR
    uv run scripts/build_parquet.py documents.jsonl.gz OUTDIR

`mirror.py` can be stopped and rerun. It does not upload finished parts again. `save_local.sh` downloads the full WACZ files to a drive and checks the SHA-256 of each file.
