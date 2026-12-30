# EPA web archive copy

A private copy of archive.epa.gov and linked pages on www.epa.gov, www3.epa.gov and other EPA subdomains.

The source is the [EPA Archive Mirror](https://source.coop/harvard-lil/epa-archive/) from the Harvard Library Innovation Lab, captured October to December 2026. Its README reports 345,455 files and 267.9 GB uncompressed. The current EPA website (live www.epa.gov pages) is outside its scope.

## Layout

- Releases: one release per WACZ file, split into parts of up to 1 GiB. `documents.jsonl.gz` is the search index from the mirror.
- `manifests/files.csv`: path, size and published SHA-256 of each file. The search index has no published checksum.
- `manifests/parts.csv`: path, part name, size and SHA-256 of each uploaded part. A file is listed after all of its parts are uploaded and its checksum matches.
- `manifests/sitemap-urls-2026-12-29.txt.gz`: the 75,509 URLs in the archive.epa.gov sitemaps on that date. All of them appear in the WACZ indexes. Two were captured as errors, and they also return errors on the live site.
- `source/`: the mirror's README, bag manifests, signatures and host certificates.

## Restore

    scripts/restore.sh archive.epa.gov-001.wacz ~/epa

Open the restored `.wacz` file in [ReplayWeb.page](https://replayweb.page/). Restoring a 20 GB file needs about 40 GB of free disk space.

## Resume the copy

    python3 scripts/mirror.py OWNER/epa-archive-mirror /tmp/epa-parts
