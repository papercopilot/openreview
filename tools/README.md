# Reconstruct daily reviewer scores

[Dataset guide](../README.md) · [Reconstruction script](reviewer_fingerprints.py) · [Plotting script](plot_fingerprints.py)

Use `reviewer_fingerprints.py` to follow individual reviews on a paper
as their scores change. It reads dated OpenReview observations directly.
The optional `plot_fingerprints.py` draws the resulting trajectories.

## Start with one paper

Use Python 3.10 or newer. Run these commands in a new directory.
The example reads the ICLR 2025 observations and keeps one paper in
the output. Each capture contains the whole edition, so filtering to
one paper still downloads the same files.

```sh
git clone --depth 1 https://github.com/papercopilot/openreview.git
cd openreview
python -m pip install scipy zstandard
python tools/reviewer_fingerprints.py \
  --venue iclr --year 2025 --paper 00SnKBGTsz \
  --out example.jsonl
```

Remove `--paper 00SnKBGTsz` to include every paper with observed scores.
Always choose a new output filename. Progress goes to standard error
and the final coverage summary goes to standard output.

### Plot the scores

```sh
python -m pip install matplotlib
python tools/plot_fingerprints.py --input example.jsonl \
  --paper 00SnKBGTsz --out example.png
```

Omit `--out example.png` to open an interactive plot on a desktop.
Each color represents a review dimension. Points mark observations.
Gaps in an individual series indicate missing or unresolved scores.

### Use local observations or a pinned release

For a local run, place the [dated files for one edition](https://huggingface.co/datasets/papercopilot/openreview/tree/main/venues/iclr/iclr2025)
in a single folder. Both `.jsonl.zst` and uncompressed `.jsonl` work.

```sh
python tools/reviewer_fingerprints.py \
  --venue iclr --year 2025 \
  --input ./captures --out local.jsonl
```

The filename pattern is `iclr2025.MMDDYYYY[.HH].jsonl.zst`.
If multiple observations share a day, the highest hour suffix wins,
including the historical `.24` suffix. An undated annual file and an
`.init` file are outside the daily series. Dates remain in chronological
order. No values are filled in for days without an observation.

Without `--input`, the tool fixes the public dataset revision before
downloading any files and checks each download. Pass `--revision` with
a full 40-character commit ID from a previous result to repeat the run.
Local runs use only the supplied files and record `revision` as `null`.

## Read the output

Each line is a JSON object for one forum. `dates` lists all selected
capture dates for the edition. Every score, method and cost array uses
the same date positions. A missing value is `null`. Unchanged scores
appear on each day they were observed.

```python
import json

with open("example.jsonl", encoding="utf-8") as source:
    paper = json.loads(next(source))

for day in ("2024-11-21", "2025-01-22"):
    i = paper["dates"].index(day)
    for name, review in paper["reviewers"].items():
        print(day, name, review["scores"]["rating"][i],
              review["method"][i], review["cost"][i])
```

The ICLR 2025 example has 46 dates and four reviews. On November 21
the four ratings in the original file are `5;6;6;8`. On January 22
they are `6;8;8;8`. The last scored date sets the reference order.

| Nov. slot | Reviewer | Nov. rating | Jan. rating | Cost |
| ---: | --- | ---: | ---: | ---: |
| 1 | R1 | 5 | 6 | 0 |
| 2 | R3 | 6 | 8 | 2 |
| 3 | R4 | 6 | 8 | 1 |
| 4 | R2 | 8 | 8 | 0 |

For R3, soundness changed from 2 to 4. Its other fingerprint scores
stayed the same. That gives a cost of 2 even though the rating also
changed. Using `--max-cost 1` leaves that November review unresolved.

### How links are made

1. A unique recorded reviewer label gives a **direct** link within
   the paper. Output names such as R1 are local to that paper. Never
   link them across papers.
2. For unlabelled ICLR 2024 and 2025 reviews the tool uses the final
   scored observation as its reference. An unlabelled review on that
   date is marked **reference**.
3. Each earlier review is compared with each reference review. The cost
   is the sum of absolute differences across the fields below. Rating
   is excluded so a rating change alone costs zero.
4. A minimum-cost one-to-one assignment pairs reviews. To test a match,
   the tool solves the assignment again without that pair. If the
   minimum total cost stays the same, the pair is ambiguous. Only
   unique matches within `--max-cost` (default 5) are marked **inferred**.

| Edition | Matching fields |
| --- | --- |
| ICLR 2024 | Confidence, correctness and technical novelty. Later exports name the last two fields soundness and contribution. |
| ICLR 2025 | Confidence, soundness, contribution and presentation |

The original dimension names stay in `scores`. The tool preserves valid
zero ratings, including those on the ICLR 2026 scale. One capture per
day is selected before matching. Repeated identical score rows for a
paper on that day count once. Conflicting score rows stop the run.

**Unresolved observations** keep their date, scores and reason in
`unresolved`. A reviewer may be missing, a new review may appear,
labels can repeat, or several assignments may cost the same. A
signature can also lack a required field. A unique assignment is still
an estimate, especially when the set of reviewers changes.

## Coverage and the original study

The command counts **individual review observations**. Its `coverage`
is `(direct + inferred) / (direct + inferred + unresolved)`. Unlabelled
reference observations are excluded. If that denominator is zero,
coverage is `null`. This measures how often a link can be made.
It cannot establish whether an inferred link is correct.

For a reproducible comparison, use the [dataset through December 18, 2026](https://huggingface.co/datasets/papercopilot/openreview/tree/53e165575bc63994af9260ef9a797e7ad70062a2)
with the default threshold. The table includes every track in each
dated file and every paper with at least one score.

| Edition | Days | Papers | Direct | Inferred | Reference | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ICLR 2024 | 77 | 7,349 | 112,276 | 1,540,990 | 0 | 503,036 |
| ICLR 2025 | 46 | 11,520 | 0 | 1,808,766 | 46,748 | 294,382 |
| ICLR 2026 | 27 | 19,882 | 1,951,809 | 0 | 0 | 104 |
| ICLR 2027 | 43 | 40,801 | 5,433,051 | 0 | 0 | 86 |

The [original study](https://arxiv.org/abs/2510.13201) counted **papers**
in the subset that needed matching. It accepted a possible assignment
at each threshold. The current tool also checks for ties and records
each uncertain observation separately.

| Maximum cost | ICLR 2024 (2,611 papers) | ICLR 2025 (5,659 papers) |
| ---: | ---: | ---: |
| 0 | 1,378 (52.78%) | 2,344 (41.42%) |
| 1 | 2,217 (84.91%) | 4,205 (74.31%) |
| 2 | 2,537 (97.17%) | 5,224 (92.31%) |
| 5 | 2,610 (99.96%) | 5,657 (99.96%) |

The [original implementation and study notes](https://github.com/papercopilot/openreview/tree/ee83a4a50f2202e88f3a329e022ce972d0da8ed8/code/iclr2026) remain available
at their historical commit. For ICLR 2026, account for the
[score reset](https://blog.iclr.cc/2025/12/03/iclr-2026-response-to-security-incident/)
when interpreting changes. Preserve reviewer anonymity.
