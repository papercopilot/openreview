# Paper Copilot OpenReview Archive

**[Download the OpenReview data on Hugging Face](https://huggingface.co/datasets/papercopilot/openreview).**
GitHub hosts the analysis code, examples and issue tracker. Current files,
historical versions and daily indexes are available on Hugging Face.

Each change to a large file on GitHub stores a complete new Git LFS
version. Downloads also use the project's bandwidth allowance.
[GitHub explains how these limits work](https://docs.github.com/en/billing/concepts/product-billing/git-lfs).

Keeping new captures on Hugging Face lets you download one edition or one
date without cloning the archive.

[Paper Copilot](https://papercopilot.com/) records publicly available
conference submissions and reviews from OpenReview. Coverage varies by
venue, year and track. Use the [processed paper lists](https://huggingface.co/datasets/papercopilot/paperlists)
for records combined with official proceedings and other public sources.

## Downloads

The [edition directory](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/editions.csv)
lists annual files, record counts and direct download links. The Hub
viewer displays this directory because the available fields vary by edition.
For dated ICLR 2027 data, see [daily observations](#iclr-2027-daily-observations).

- [Files by venue](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues)
- [ICLR 2025](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/venues/iclr/iclr2025.jsonl.zst)
- [Catalog of editions, earlier versions and SHA-256 checksums](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/catalog.json)

With Python 3.10 or later, [download.py](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/tools/download.py)
lists available files and verifies the data it saves. Run it from the root of this
repository with a new output path. Compressed files are decompressed automatically.

```sh
python -m pip install zstandard
python tools/download.py openreview
python tools/download.py openreview venues/iclr/iclr2025.jsonl.zst --out iclr2025.jsonl
python tools/download.py openreview venues/iclr/iclr2025.jsonl.zst --versions
```

For a historical file, add `--oid` followed by the 40-character version
identifier from `--versions` and choose a new output filename. To reproduce
a specific catalog, add `--revision` and its Hugging Face commit ID.
The checksum covers the restored data. Contact addresses in the new
exports are masked, so exports can differ from older copies.

## ICLR 2027 daily observations

The [OpenReview calendar](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/venues/iclr/iclr2027/meta.json)
gives the latest Pacific date and the time of each observation.
The [annual list](https://huggingface.co/datasets/papercopilot/paperlists/resolve/main/iclr/iclr2027.json)
is a separate release and can be older.

The included [restore_daily.py](https://huggingface.co/datasets/papercopilot/openreview/resolve/main/tools/restore_daily.py)
runs with Python 3.10 or newer and the `zstd` command.

```sh
python tools/restore_daily.py --date latest --out iclr-2027-latest
python tools/restore_daily.py --date 2026-12-14 --out iclr-2027-dec14
```

Each new directory contains the original `iclr2027.jsonl` and its
processed paper list `iclr2027.json`. The tool reconstructs the array
with paper and forum identifiers and checks both SHA-256 digests.
Use `--openreview-revision` with the printed commit to repeat a download.
[Earlier daily lists](https://huggingface.co/datasets/papercopilot/paperlists/tree/4fd279db27e44f04b945ad84eb8cbdba8dee3e68/iclr/iclr2027)
remain available. For the previous two-index format, supply both commit IDs
from the [last paired publication](https://huggingface.co/datasets/papercopilot/openreview/resolve/a55fcb07d677a8f8b50d55060eaba6abec69e558/archives/iclr2027/pair.json)
with `--openreview-revision` and `--paperlists-revision`.

## Reading the files

| Folder | Contents |
| --- | --- |
| `venues/` | Annual records, initial observations and dated snapshots where available |
| `authors/` | Author metadata and affiliations by forum ID |
| `pdf/` | PDF metadata by forum ID |

A `.jsonl.zst` file contains one JSON object per line after decompression.
Match papers across dates by forum ID. Review order can change between
observations. A missing score or an absent paper does not establish a
decision. Use only complete observations for time series. The historical
ICLR 2026 file dated November 9, 2025 is flagged as truncated. Only its
complete records are available.

Use these data for aggregate research. Respect reviewer anonymity and
check fields against the conference's review form before comparing years.

## Timestamped ICLR Subset

The archive also includes timestamped ICLR snapshots for studying how
review scores evolve over time. This subset is the data release behind
the ICLR Daily Score Archive used in
[Paper Copilot: Tracking the Evolution of Peer Review in AI Conferences](https://arxiv.org/abs/2510.13201).
The paper is affiliated with the University of Southern California,
University of Cambridge, Stanford University, and Paper Copilot.

Find earlier ICLR observations in the
[ICLR archive](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr).
A name such as `iclr2025.11212024.jsonl.zst` records a November 21, 2024
capture for ICLR 2025. Some legacy names include an hour after the date.
The historical analysis scripts expect decompressed JSON arrays. To use a
JSON Lines snapshot with them, convert one capture at a time, retaining
its date in the output filename.

```sh
python tools/download.py openreview venues/iclr/iclr2025/iclr2025.11212024.jsonl.zst --out capture.jsonl
python -c "import json,sys; json.dump([json.loads(s) for s in sys.stdin if s.strip()],sys.stdout)" < capture.jsonl > iclr2025.11212024.json
```

Processing code for this subset lives under `code/iclr2026/`:

| Path | Purpose |
| --- | --- |
| `code/iclr2026/temporal.py` | Traces reviewer identities across timestamped snapshots and builds reviewer-level temporal JSON. |
| `code/iclr2026/temporal_visual.py` | Visualizes traced reviewer-score footprints. |

Example visualization generated from traced ICLR reviewer footprints:

![Example reviewer-score footprint](code/iclr2026/reviewer-footprint-example.jpg)

The temporal pipeline builds reviewer-level JSON files named:

```text
iclrYYYY_threshold<k>_<n>_reviewers.json
```

The same derived record can be written in first/last mode or full-sequence
mode. The snippet below shows one reviewer from the same paper in both
modes.

With `--first_last_only`:

```json
{
  "id": "00SnKBGTsz",
  "title": "DataEnvGym: Data Generation Agents in Teacher Environments with Student Feedback",
  "tracing_score": 2,
  "review": {
    "rVo8": {
      "rating": "5;6",
      "confidence": "4;4",
      "soundness": "2;2",
      "contribution": "3;3",
      "presentation": "3;3"
    }
  }
}
```

With `--first_last_only` disabled:

```json
{
  "id": "00SnKBGTsz",
  "title": "DataEnvGym: Data Generation Agents in Teacher Environments with Student Feedback",
  "tracing_score": 2,
  "review": {
    "rVo8": {
      "rating": "5;5;5;5;5;5;5;5;5;5;5;5;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6;6",
      "confidence": "4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4;4",
      "soundness": "2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2;2",
      "contribution": "3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3",
      "presentation": "3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3;3"
    }
  }
}
```

For ICLR 2024/2025, each timestamped paper record stores all reviewer
scores for that paper at one collection time. Fields such as `rating`,
`confidence`, `soundness`, and `contribution` follow the same reviewer
order, and that order is sorted by `rating`. This is enough to describe a
single snapshot, but not enough to directly build per-reviewer score
trajectories: if a reviewer changes their rating, their place in the
rating-sorted list can change in the next snapshot.

The recovery idea is simple: use the non-rating scores as the reviewer's
fingerprint. `rating` controls the sorting, so a rating change can move a
reviewer in the list; `confidence`, `soundness`, `contribution`, and the
other non-rating fields move with that reviewer. The code ignores
`rating`, matches reviewers by the non-rating fields, and records the
minimum allowed difference as `tracing_score`.

The toy examples below use `R = rating`, `C = confidence`, and `S =
soundness`; `[...]` marks the reviewer being traced. The real code uses all
non-rating dimensions available for that year.

The per-reviewer matching cost is:

```math
\mathrm{tracing\_score} =
\begin{cases}
-1, & \text{if no remapping is needed} \\
\sum_{d \in D_{\text{non-rating}}} |d_{\text{before}} - d_{\text{after}}|, & \text{otherwise}
\end{cases}
```

A larger `tracing_score` means the match required more non-rating mismatch,
so the recovered reviewer trajectory is less reliable.

<table>
  <thead>
    <tr>
      <th width="24%">Before</th>
      <th width="24%">After</th>
      <th width="34%"><code>tracing_score</code></th>
      <th width="18%">What changed</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><code>unchanged = -1</code></td>
      <td>Nothing changed; no remapping was needed.</td>
    </tr>
    <tr>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><pre><code>R: 4, 7, 8, [9]
C: 2, 4, 4, [3]
S: 2, 4, 5, [3]</code></pre></td>
      <td><code>abs(C: 3-3) + abs(S: 3-3) = 0</code></td>
      <td>Moved by rating; non-rating scores match.</td>
    </tr>
    <tr>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><pre><code>R: 4, 7, 8, [9]
C: 2, 4, 4, [4]
S: 2, 4, 5, [3]</code></pre></td>
      <td><code>abs(C: 3-4) + abs(S: 3-3) = 1</code></td>
      <td>Moved; one non-rating score differs by one point.</td>
    </tr>
    <tr>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><pre><code>R: 4, 7, 8, [9]
C: 2, 4, 4, [4]
S: 2, 4, 5, [4]</code></pre></td>
      <td><code>abs(C: 3-4) + abs(S: 3-4) = 2</code></td>
      <td>Moved; two non-rating scores differ by one point.</td>
    </tr>
    <tr>
      <td><pre><code>R: 4, [6], 7, 8
C: 2, [3], 4, 4
S: 2, [3], 4, 5</code></pre></td>
      <td><pre><code>R: 4, 7, 8, [9]
C: 2, 4, 4, [6]
S: 2, 4, 5, [6]</code></pre></td>
      <td><code>abs(C: 3-6) + abs(S: 3-6) = 6 (&gt;2)</code></td>
      <td>Larger-difference or unrecovered cases.</td>
    </tr>
  </tbody>
</table>

Recovery summary, cumulative by maximum allowed `tracing_score`:

| Conference | Total records | `<= 0` | `<= 1` | `<= 2` | Final recovered (`<= 5`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| ICLR 2024 | 2,611 | 1,378 (52.78%) | 2,217 (84.91%) | 2,537 (97.17%) | 2,610 (99.96%) |
| ICLR 2025 | 5,659 | 2,344 (41.42%) | 4,205 (74.31%) | 5,224 (92.31%) | 5,657 (99.96%) |

For ICLR 2026, the snapshots also capture the late-November 2025 reviewer
identity leak and score reset
([OpenReview note](https://openreview.net/forum?id=uAkexWJ7dW&noteId=ObG5ao5t4e)).
Score changes across that boundary should be interpreted as the reset
event, not ordinary reviewer-score movement.

ICLR 2024 uses `rating`, `confidence`, `correctness`, and
`technical_novelty`; ICLR 2025/2026 use `rating`, `confidence`,
`soundness`, `contribution`, and `presentation`.

Paper links:

- ICLR 2026 poster:
  [iclr.cc/virtual/2026/poster/10010812](https://iclr.cc/virtual/2026/poster/10010812)
- OpenReview:
  [openreview.net/forum?id=CyKVrhNABo](https://openreview.net/forum?id=CyKVrhNABo)
- arXiv:
  [arxiv.org/abs/2510.13201](https://arxiv.org/abs/2510.13201)

If you use the timestamped ICLR subset, please cite:

```bibtex
@inproceedings{yang2026papercopilot,
  title = {Paper Copilot: Tracking the Evolution of Peer Review in AI Conferences},
  author = {Yang, Jing and Wei, Qiyao and Pei, Jiaxin},
  booktitle = {The Fourteenth International Conference on Learning Representations},
  year = {2026},
  url = {https://openreview.net/forum?id=CyKVrhNABo}
}
```
