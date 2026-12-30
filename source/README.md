# EPA Archive Mirror

This repository mirrors the U.S. Environmental Protection Agency's [Web Archive](https://archive.epa.gov/), which documents the EPA's public web presence from the 1990s to the 2010s. According to the EPA, the archive will be permanently shut down on December 31, 2026.

Totaling 267.9 gigabytes uncompressed, this collection was captured from EPA domains in October–December 2026. Its contents include hundreds of thousands of web pages, PDFs, images, and datasets, including pesticide evaluations, oil spill reports, air quality data, news releases, and more. You can search and browse the data here: [EPA Archive Mirror](https://lil.law.harvard.edu/epa-archive-mirror/).

The EPA Archive Mirror is maintained by the [Library Innovation Lab](https://lil.law.harvard.edu/) at Harvard Law School Library as part of our [Public Data Project](https://lil.law.harvard.edu/our-work/public-data-project/).

![Logo for the Public Data Project at Harvard Law School Library](https://lil-blog-media.s3.amazonaws.com/pdp-logo-hlsl.svg)

## Contents

- [Navigation](#navigation)
- [Method](#method)
  - [Broken links](#broken-links)
  - [Invalid resources](#invalid-resources)
- [Inventory](#inventory)
- [Changelog](#changelog)

## Navigation

This mirror is organized in hierarchical "bags" as described by the [BagIt standard](https://doi.org/10.17487/RFC8493) (RFC 8493). Each subdirectory of `collection` is a bag corresponding to one or more EPA subdomains:

```sh
epa-archive/
├── _search/              # Shared index files to support web search
├── collection/
│   ├── _index/           # Shared index for all other bags
│   ├── archive.epa.gov/  # Web archives for archive.epa.gov
│   ├── epa.gov/          # Web archives for various *.epa.gov subdomains
│   ├── www.epa.gov/      # Web archives for www.epa.gov
│   └── www3.epa.gov/     # Web archives for www3.epa.gov
├── collection.json       # Manifest listing all WACZs in collection
└── README.md             # You are here
```

Inside each bag are a `data` directory containing [WACZ files](https://specs.webrecorder.net/wacz/latest/) and host certificate records, a `signature` directory whose contents attest to the bag's authenticity, and tag files that list the bag's contents:

```sh
epa-archive/collection/archive.epa.gov/
├── data/
│   ├── hosts/
│   │   ├── archive.epa.gov-20261028T053541Z.json
│   │   ├── archive.epa.gov-20261028T053541Z.pem
│   │   └── …
│   ├── archive.epa.gov-001.wacz
│   ├── archive.epa.gov-002.wacz
│   └── …
├── signature/
│   ├── tagmanifest-sha256.txt.p7s
│   └── tagmanifest-sha256.txt.tsr
├── bag-info.txt
├── bagit.txt
├── manifest-sha256.txt
└── tagmanifest-sha256.txt
```

The `collection/_index` directory is a special bag containing CSV files describing the other bags:

```sh
epa-archive/collection/_index/data/
├── bags.csv   # List of bags
└── warcs.csv  # List of WARC archives by WACZ file
```

## Method

Contents of the EPA Archive Mirror were captured from EPA web domains on October 26–November 8, December 4–5, and December 22, 2026, using [HTTPX](https://www.python-httpx.org/) and [WARCIO](https://github.com/webrecorder/warcio/). Web pages and other resources were identified via the EPA's search index, EPA sitemaps, URLs found within the EPA Web Archive, URLs listed on other websites, inference from patterns in EPA directory structures, and lists supplied by archive users.

The capture process followed links within the EPA Web Archive and out to other EPA subdomains. Links within the Web Archive were followed exhaustively, while linked pages on other EPA subdomains were captured to a maximum of one hop. Redirects were captured in full, including both the redirecting page and the destination. Linked resources, such as stylesheets, scripts, and images, were captured for every page and every host to support accurate playback of archived pages. Live pages from the current EPA website were excluded from capture, apart from resources required by archived pages.

### Broken links

A number of EPA resources linked within the archive no longer exist, and are only represented in the EPA Web Archive as "File not found" pages. These have been faithfully captured as provided by the EPA. If you encounter a broken link, it's worth querying sources that may have captured the URL at another time, such as the Internet Archive's [Wayback Machine](https://web.archive.org/).

### Invalid resources

Some EPA resources linked within the archive are corrupted or incomplete; for example, PDFs that cannot be opened. These, too, have been faithfully captured as provided by the EPA. If you encounter a file that isn't loading as expected, consider referring to other sources such as the Wayback Machine to validate your results and investigate further.

## Inventory

The EPA Archive Mirror includes more than 345,000 unique files. This count includes EPA documents such as PDFs and web pages, as well as files linked within web pages, like images, videos, scripts, stylesheets, and so on.

The bulk of the collection represents the EPA's web presence from the mid-1990s to the mid-2010s. Noteworthy items include materials on the regulation of pesticides and hazardous waste, a comprehensive archive of EPA Newsroom releases, records from disasters such as the Deepwater Horizon oil spill and the Dan River coal ash spill, and the National Air Toxics Assessments for 1996, 1999, and 2002.

Here is a rough breakdown of the contents by media type:

| Type        | Count (files) | Size (uncompressed) |
| ----------- | ------------: | ------------------: |
| Web pages   |       105,980 |              2.2 GB |
| PDFs        |       122,819 |            170.8 GB |
| Images      |        63,713 |              5.0 GB |
| Data        |        35,285 |             52.1 GB |
| Audio/video |         2,591 |             33.4 GB |
| Other       |        15,067 |              4.3 GB |
| **Total**   |   **345,455** |        **267.9 GB** |


## Changelog

* December 22, 2026: Updated with refreshed sitemaps and 159 previously uncaptured files. (Our thanks to Robert Owens for bringing these to our attention.) Mirror now contains 345,455 files, totaling 267.9 GB uncompressed.
* December 11, 2026: Initial release. Mirror contains 345,296 files, totaling 267.9 GB uncompressed.
