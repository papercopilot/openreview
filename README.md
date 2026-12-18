# OpenReview data and analysis

[Paper Copilot](https://papercopilot.com/) records how public submissions,
reviews and decisions change over time. This repository includes the
readers for downloading one conference or date and the analysis code
behind the [ICLR score archive study](https://arxiv.org/abs/2510.13201).
The examples below follow one paper from its initial scores to a later
decision.

[Browse all venues and years](EDITIONS.md) · [Annual files as CSV](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/editions.csv) · [Reviewer matching](code/iclr2026/README.md)

## Choose a starting point

| Annual file | Rows | What you can explore |
| --- | ---: | --- |
| [NeSy 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/nesy/nesy2025.jsonl.zst) | 23 | A small file with ratings and confidence |
| [ICLR 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025.jsonl.zst) | 13,697 | Main track and workshops, with dated captures available separately |
| [NeurIPS 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/nips/nips2025.jsonl.zst) | 10,763 | Public records under the venue code `nips` |

Each row is **one submission at one observation**, with the available
review scores together. A venue may expose only part of its submissions
or reviews. For a bibliography combining OpenReview with official
conference sites and proceedings, use [Paperlists](https://huggingface.co/datasets/papercopilot/paperlists).

## Where the files live

| In this repository | Purpose |
| --- | --- |
| [tools/download.py](tools/download.py) | List editions and restore a specific file version |
| [tools/restore_daily.py](tools/restore_daily.py) | Recreate a matched daily observation and paper list |
| [code/iclr2026/](code/iclr2026/) | Trace reviewer score changes and plot trajectories |
| [code/utils/match.py](code/utils/match.py) | Explore how score vectors match across observations |

[Hugging Face](https://huggingface.co/datasets/papercopilot/openreview) holds the observations and their history.
A change to a large Git LFS file stores a full new version and downloads
count toward [GitHub's bandwidth allowance](https://docs.github.com/en/billing/concepts/product-billing/git-lfs).
Keeping the archive on the Hub lets you clone just the code and download
the dates you need.

* **Annual records.** In [venues/iclr/](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr),
  `iclr2025.jsonl.zst` is the annual export. An optional `.init` file
  holds an initial observation. An undated name gives no collection time.
* **Dated records.** In [venues/iclr/iclr2025/](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2025),
  `iclr2025.11212024.jsonl.zst` was collected on November 21, 2024.
  The date is `MMDDYYYY`. Some older filenames also include an hour.
* **Additional metadata.** [authors/](https://huggingface.co/datasets/papercopilot/openreview/tree/main/authors) and
  [pdf/](https://huggingface.co/datasets/papercopilot/openreview/tree/main/pdf) hold author, affiliation and document
  metadata for selected editions. Match these files by forum ID.
* **History.** [catalog.json](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/catalog.json) lists file
  versions, row counts and checksums. The reader extracts just the
  requested version from [history/](https://huggingface.co/datasets/papercopilot/openreview/tree/main/history).

## Read an annual file

Direct downloads ending in `.jsonl.zst` contain Zstandard-compressed
JSON Lines. After decompression, read one JSON object per line. The
reader handles decompression, verifies the restored bytes and prints
their SHA-256 checksum. Give it a new output filename each time.

Start in a terminal with Git and Python 3.10 or newer. If you already
have this repository, run the Python commands from its root.

```sh
git clone --depth 1 https://github.com/papercopilot/openreview.git
cd openreview
python -m pip install zstandard
OR_REV=ab40726dadd77b07b9a049ff581ffb8949e87606
python tools/download.py openreview venues/iclr/iclr2025.jsonl.zst \
  --revision "$OR_REV" --out reviews.jsonl
```

Run this Python example in the same directory.

```python
import json
from collections import Counter

tracks = Counter()
main = set()
with open("reviews.jsonl", encoding="utf-8") as source:
    for line in source:
        paper = json.loads(line)
        tracks[paper["track"]] += 1
        if paper["track"] == "main":
            main.add(paper["id"])

print(sum(tracks.values()), len(tracks), len(main))
```

**Expected output** `13697 36 11672`. There are 11,672 distinct
main-track forum IDs and 2,025 records in the other tracks.
The [corresponding paper list](https://huggingface.co/datasets/papercopilot/paperlists/resolve/15b56b22978daeef614dae3dc84faac06b32d1c0/iclr/iclr2025.json)
has 11,677 rows. Three forum IDs recur, so joining `id` to the list's
`openreview_forum` gives the same 11,672 distinct IDs. A row-by-row
join would count some submissions more than once.

To check the match, use the same reader to get the corresponding list.

```sh
python tools/download.py paperlists iclr/iclr2025.json \
  --revision 290897497ef6cad3066cc6dbc0761b350909eb98 --out papers.json
```

```python
import json

with open("reviews.jsonl", encoding="utf-8") as source:
    rows = map(json.loads, source)
    main = {p["id"] for p in rows if p.get("track") == "main"}
with open("papers.json", encoding="utf-8") as source:
    papers = json.load(source)
forums = {p["openreview_forum"] for p in papers}
print(len(papers), len(forums), forums == main)
```

**Expected output** `11677 11672 True`.

## Follow a paper through two captures

Use the same terminal and the `OR_REV` value above. The conference year
stays 2025 even for reviews written in 2024.

```sh
folder=venues/iclr/iclr2025
python tools/download.py openreview "$folder/iclr2025.11212024.jsonl.zst" \
  --revision "$OR_REV" --out nov.jsonl
python tools/download.py openreview "$folder/iclr2025.01222025.jsonl.zst" \
  --revision "$OR_REV" --out jan.jsonl
```

```python
import json
from statistics import mean

for filename in ("nov.jsonl", "jan.jsonl", "reviews.jsonl"):
    with open(filename, encoding="utf-8") as source:
        rows = map(json.loads, source)
        paper = next(p for p in rows if p["id"] == "00SnKBGTsz")
    scores = [float(s) for s in paper["rating"].split(";") if s]
    print(filename, paper["status"], scores, mean(scores) if scores else None)
```

| Observation | Status | Ratings | Mean |
| --- | --- | --- | ---: |
| November 21, 2024 | Active | 5, 6, 6, 8 | 6.25 |
| January 22, 2025 | Poster | 6, 8, 8, 8 | 7.50 |
| Annual export | Spotlight | 6, 8, 8, 8 | 7.50 |

The scores stayed the same between January and the annual export while
the public decision label changed. Record which capture you used.

* **Submission identity.** Use `id` (the forum ID) within an edition.
  Titles, status and the order of the rows can change.
* **Review values.** In these captures, `rating` and `confidence` are
  semicolon-separated strings. Empty ratings mean no observed scores.
  `rating_avg` can be a number in a snapshot or a pair of mean and
  standard deviation in the annual file. Check the scale for each year.
* **Reviewer order.** The 2024 and 2025 captures sort reviews by rating.
  Positions can change when scores change. The [matching guide](code/iclr2026/README.md)
  explains how non-rating fields help reconstruct trajectories, with
  examples and recovery rates. Use these estimates for aggregate analysis
  and respect reviewer anonymity.

For ICLR 2026, the historical November 9, 2025 file was truncated.
Only 14,820 complete rows survived. Exclude that observation from
longitudinal counts. The [late-November score reset](https://blog.iclr.cc/2025/12/03/iclr-2026-response-to-security-incident/)
also interrupts ordinary score comparisons.

## Reproduce an earlier version

A date identifies an observation. A file for that date can itself have
several versions. Run `python tools/download.py openreview` to list current
paths. Use `--versions` on a path to include earlier versions.

```sh
path=venues/iclr/iclr2025/iclr2025.01012025.json
python tools/download.py openreview "$path" --versions --revision "$OR_REV"
python tools/download.py openreview "$path" --revision "$OR_REV" \
  --oid 35a68765c65799086d88bc860c41452b477b125c --out january.json
```

Here `--revision` selects a Hub commit containing the catalog. The
`--oid` value chooses a version within that catalog. This older file
is a JSON array with 11,677 rows. Keep its original `.json` extension.
Public exports mask contact addresses, so their checksums may differ
from old local copies.

## ICLR 2027 by date

For the state of a submission on a particular day, use the
[observation calendar](https://huggingface.co/datasets/papercopilot/openreview/blob/main/venues/iclr/iclr2027/meta.json).
The annual file can be older. The calendar uses Pacific dates, with one
selected capture per day. `latest` gives the newest date and `completed_at`
gives the collection time for each entry in `snapshots`.

Run the included daily reader from the repository root with Python 3.10+
and the `zstd` command on your path.
The Python package `zstandard` alone does not install that command.

```sh
python tools/restore_daily.py --date 2026-12-14 --out iclr-2027-dec14
```

The new directory contains `iclr2027.jsonl` (observations) and
`iclr2027.json` (the paper list reconstructed from those observations).
The reader verifies both checksums. The December 14 capture has 42,762
records. For a new date, use `--date latest` and a fresh output directory.
Save the printed commit and pass it back with `--openreview-revision` to
repeat the same selection.

For older runs that used [two separate indexes](https://huggingface.co/datasets/papercopilot/openreview/resolve/a55fcb07d677a8f8b50d55060eaba6abec69e558/archives/iclr2027/pair.json),
pass the two recorded commits as `--openreview-revision` and
`--paperlists-revision`. The [earlier daily lists](https://huggingface.co/datasets/papercopilot/paperlists/tree/4fd279db27e44f04b945ad84eb8cbdba8dee3e68/iclr/iclr2027)
remain accessible at that version.

## Research and citation

If you use the timestamped ICLR subset, cite the archive study.
[Paper](https://arxiv.org/abs/2510.13201) · [ICLR poster](https://iclr.cc/virtual/2026/poster/10010812) · [Analysis code](https://github.com/papercopilot/openreview/tree/main/code/iclr2026)

```bibtex
@inproceedings{yang2026papercopilot,
  title = {Paper Copilot: Tracking the Evolution of Peer Review in AI Conferences},
  author = {Yang, Jing and Wei, Qiyao and Pei, Jiaxin},
  booktitle = {The Fourteenth International Conference on Learning Representations},
  year = {2026},
  url = {https://openreview.net/forum?id=CyKVrhNABo}
}
```

[Report a data or reader issue](https://github.com/papercopilot/openreview/issues)
with the venue, track, filename and version.
