# Paper Copilot OpenReview Archive

How often do reviewers revise a score? Which scores change together?
[Paper Copilot](https://papercopilot.com/) records public OpenReview
submissions, reviews and decisions across **74 conference editions
at 29 venues**. For selected editions, dated observations let you
follow the same paper through review, rebuttal and decisions.

[Browse all editions](EDITIONS.md) · [Daily review scores](#daily-review-scores) · [Reconstruct reviewer histories](tools/README.md) · [Study and citation](#research-and-citation)

![Original ICLR study plot of rating, confidence, soundness, contribution and presentation across dates for four reviews](tools/img/reviewer-footprint-example.jpg)

*One paper, four reviews. Each row in this figure from the ICLR study
follows an anonymous review. Red shows the rating. The other colors
show confidence, soundness, contribution and presentation.*

## What's in the archive

Each row describes one submission at one observation. Public coverage
varies by venue, track and year. A workshop may appear alongside the
main track. For one processed paper list per edition, including papers
from official conference sites, see [Paperlists](https://huggingface.co/datasets/papercopilot/paperlists).

| Collection | What it contains | Example download |
| --- | --- | --- |
| [venues/](venues/) | Annual submission records with available metadata, scores and decisions | [ICLR 2025 · 13,697 rows](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025.jsonl.zst) |
| [Dated observations](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2025) | Repeat captures of the same conference | [November 21, 2024](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025/iclr2025.11212024.jsonl.zst) |
| [authors/](authors/) | Author profiles and affiliations for selected editions | [ICLR 2025 authors](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/authors/iclr/iclr2025.jsonl.zst) |
| [pdf/](pdf/) | Document metadata, including file size where available | [ICLR 2025 PDF metadata](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/pdf/iclr/iclr2025.jsonl.zst) |
| [tools/](tools/README.md) | Daily score reconstruction and a 3D plot for a single submission | [Reviewer fingerprints](tools/reviewer_fingerprints.py) |

Each data folder on GitHub links to its files on [Hugging Face](https://huggingface.co/datasets/papercopilot/openreview).
A changed Git LFS file uses its full size again, and downloads count
toward [GitHub's bandwidth allowance](https://docs.github.com/en/billing/concepts/product-billing/git-lfs).
Hosting the observations on Hugging Face keeps this repository small.
You can download a single edition or day directly from the indexes.

## Read a submission

The `.jsonl.zst` files contain Zstandard-compressed JSON Lines. After
decompression, each line is a JSON object. Start with the small
[NeSy 2025 file](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/nesy/nesy2025.jsonl.zst).
Install `zstandard` with `python -m pip install zstandard` and run this
example in Python.

```python
import json
from urllib.request import urlopen
import zstandard as zstd

base = "https://huggingface.co/datasets/papercopilot/openreview/resolve/"
revision = "7dbc42efe90a89d3c413bfcb06440808f3bca6c8"
url = base + revision + "/venues/nesy/nesy2025.jsonl.zst"
with urlopen(url) as response, zstd.open(response, "rt", encoding="utf-8") as lines:
    papers = [json.loads(line) for line in lines]

print(len(papers))  # 23
print(papers[0]["rating"], papers[0]["confidence"])  # 5;7;7 4;3;4
```

In the first row, three reviewers gave ratings of 5, 7 and 7.
The second reviewer's confidence was 3. The same position links
dimensions **within one observation**. Across dates, the order can change.

| Field | How to interpret it |
| --- | --- |
| `id` | OpenReview forum ID. Join a paper to the same edition's author and PDF records by this key. Check for repeated IDs. |
| `title`, `abstract`, `keywords`, `primary_area` | Submission metadata, where public |
| `track`, `status` | Track and the observed decision or submission state |
| `author`, `authorids`, `aff`, `aff_domain` | Author and affiliation metadata where available |
| `rating`, `confidence`, `soundness` and other dimensions | Individual scores separated by semicolons. Forms and scales vary by edition. Keep empty positions when parsing. |
| `rating_avg` | A mean in some snapshots, a mean and standard deviation pair in other files |
| `wc_review`, `reply_authors`, `reply_reviewers` | Review word counts and reply counts when available |

For example, [ICLR 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025.jsonl.zst) includes
36 tracks. Filtering to `track == "main"` leaves 11,672 distinct forum IDs.
Those match the `openreview_forum` values in the [processed list](https://huggingface.co/datasets/papercopilot/paperlists/resolve/15b56b22978daeef614dae3dc84faac06b32d1c0/iclr/iclr2025.json),
where three repeated IDs bring the row count to 11,677.

## Daily review scores

The year in a folder names the conference. The date in a filename tells
you when the scores were observed. For example, in `venues/iclr/` the
following files have different roles.

| File | Meaning |
| --- | --- |
| `iclr2025.jsonl.zst` | Annual export |
| `iclr2025.init.jsonl.zst` | Initial observation, when supplied. The name alone gives no capture date. |
| `iclr2025.11212024.jsonl.zst` | November 21, 2024, in `MMDDYYYY` format, inside the `iclr2025/` folder |
| `iclr2026.11112025.22.jsonl.zst` | A capture on November 11, 2025 with an hour suffix, inside `iclr2026/` |

Browse [ICLR 2024](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2024),
[2025](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2025),
[2026](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2026),
[2027](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2027) and
[NeurIPS 2026](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/nips/nips2026).
The [ICLR 2027 calendar](https://huggingface.co/datasets/papercopilot/openreview/blob/main/venues/iclr/iclr2027/meta.json)
uses Pacific dates. Read `latest` for the newest capture and `completed_at`
for its collection time. Dates can be irregular. A single capture gives
only one observation.

### What changed for one ICLR paper?

The same submission, [DataEnvGym](https://openreview.net/forum?id=00SnKBGTsz),
appears in all three files below.

| Observation | Status | Ratings in file order | Mean |
| --- | --- | --- | ---: |
| [November 21, 2024](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025/iclr2025.11212024.jsonl.zst) | Active | 5, 6, 6, 8 | 6.25 |
| [January 22, 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025/iclr2025.01222025.jsonl.zst) | Poster | 6, 8, 8, 8 | 7.50 |
| [Annual export](https://huggingface.co/datasets/papercopilot/openreview/resolve/7dbc42efe90a89d3c413bfcb06440808f3bca6c8/venues/iclr/iclr2025.jsonl.zst) | Spotlight | 6, 8, 8, 8 | 7.50 |

The last review in November matches the second review in January.
Both ratings are 8. The decision label later changed while those
ratings stayed the same.

### Reconstruct daily reviewer fingerprints

Use Python 3.10 or newer. The command downloads the dated observations
for one edition, checks their contents and writes one JSON line per
paper with scores. Add `--paper 00SnKBGTsz` to keep just the example.

```sh
git clone --depth 1 https://github.com/papercopilot/openreview.git
cd openreview
python -m pip install scipy zstandard
python tools/reviewer_fingerprints.py \
  --venue iclr --year 2025 --out fingerprints.jsonl
```

When a capture records reviewer labels the tool follows those labels
within the paper. Older ICLR exports sorted reviews by rating. For
those observations, the *fingerprint* is a vector of the other scores.
For candidate reviews *i* and *j*, the matching cost is
**d(i, j) = Σₖ |xᵢₖ − xⱼₖ|**, summed over the non-rating dimensions.
The tool minimizes the total cost across reviewers and leaves ambiguous
pairs unresolved. Estimated links are marked separately in the output.

The [original study](https://arxiv.org/abs/2510.13201) found an assignment
within a cost of five for 2,610 of 2,611 ICLR 2024 papers and 5,657 of
5,659 ICLR 2025 papers that needed matching. That is **99.96% of each
subset**. Reviewer identities remain unknown. The
[tools guide](tools/README.md) explains the stricter tie rule, shows the
worked assignment and plots a paper's history.

### Limits and reproducibility

* Check the capture dates and the review form before comparing years.
  For ICLR 2026, the November 9, 2025 export was incomplete. The
  [late-November score reset](https://blog.iclr.cc/2025/12/03/iclr-2026-response-to-security-incident/)
  also interrupted normal score changes.
* Keep the dataset revision with your results. The [catalog](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/catalog.json)
  records file versions and checksums. The [annual CSV](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/editions.csv)
  links to fixed downloads. A live calendar can include newer captures.
* Use these records for aggregate research and respect reviewer anonymity.

## Research and citation

If you use the timestamped ICLR subset, please cite the archive study.
[Paper](https://arxiv.org/abs/2510.13201) · [ICLR poster](https://iclr.cc/virtual/2026/poster/10010812) · [Original analysis code](https://github.com/papercopilot/openreview/tree/ee83a4a50f2202e88f3a329e022ce972d0da8ed8/code/iclr2026)

```bibtex
@inproceedings{yang2026papercopilot,
  title = {Paper Copilot: Tracking the Evolution of Peer Review in AI Conferences},
  author = {Yang, Jing and Wei, Qiyao and Pei, Jiaxin},
  booktitle = {The Fourteenth International Conference on Learning Representations},
  year = {2026},
  url = {https://openreview.net/forum?id=CyKVrhNABo}
}
```

[Report a data or tool issue](https://github.com/papercopilot/openreview/issues)
with the venue, track, filename and version.
