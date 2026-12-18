# Following reviewer scores across ICLR snapshots

A rating can move from the second slot to the fourth when it increases.
The ICLR 2024 and 2025 observations sort the reviews on each paper by
rating. Within a snapshot, the confidence and other score fields use the
same order. Across snapshots, matching slot 2 to slot 2 can therefore
give a different reviewer's score.

[Dataset and downloads](../../README.md) · [Matching code](temporal.py) · [Visualization](temporal_visual.py) · [Study](https://arxiv.org/abs/2510.13201)

## Trace one submission

Start in the repository root with `nov.jsonl` and `jan.jsonl` from
[the two-capture example](../../README.md#follow-a-paper-through-two-captures).
The following uses the original matching function on those two files.

```sh
python -m pip install numpy scipy tqdm tabulate
```

```python
import json
import sys
from types import SimpleNamespace

sys.path.insert(0, "code/iclr2026")
import temporal

temporal.set_global_config(SimpleNamespace(year=2025))
days = []
for name, date in [("nov.jsonl", "11212024"), ("jan.jsonl", "01222025")]:
    with open(name, encoding="utf-8") as source:
        rows = map(json.loads, source)
        paper = next(p for p in rows if p["id"] == "00SnKBGTsz")
    days.append(dict(paper, time_code=date))

for limit in (0, 1, 2):
    trace = temporal.trace_with_hungarian(days, max_cost_threshold=limit)
    print(limit, list(map(int, trace[0]["11212024"])))
```

The numbers in each array are zero-based positions in January, in
November's order. A `-1` in the array marks an unmatched review.

| Maximum difference | November → January | Interpretation |
| ---: | --- | --- |
| 0 | `[0, -1, -1, 1]` | Two exact matches on the non-rating fields |
| 1 | `[0, -1, 3, 1]` | A third match passes with one point of difference |
| 2 | `[0, 2, 3, 1]` | All four positions have a candidate |

The last review in November maps to January's second slot. Its rating
was 8 both times. Comparing the last slot alone would hide that move.

## How the match is scored

[temporal.py](temporal.py) uses the final observation as the reference.
For each earlier day it sums absolute differences over non-rating fields
for every possible pair, finds the minimum-cost one-to-one assignment
with the Hungarian algorithm, then rejects pairs above the threshold.

| Conference | Fields used in the cost |
| --- | --- |
| ICLR 2024 | Confidence, correctness, technical novelty |
| ICLR 2025 and 2026 | Confidence, soundness, contribution, presentation |

For example, if a review moves from 6 to 9 while confidence and
soundness stay at 3, its cost is zero when the other fields also stay
fixed. Moving confidence to 4 adds one. Moving both values to 4 adds two.
Equal costs can produce ambiguous matches. Compare complete captures
with consistent review counts and populated dimensions before using this
function. A missing review or an extra reviewer can break that assumption.

At the **paper level**, `tracing_score` is the smallest tested threshold
at which the reconstruction succeeded. A paper-level `-1` means the
stability check already passed. Its meaning differs from `-1` in the
position arrays above.

## Reported recovery results

These are cumulative counts for the records that needed matching in the
original analysis. A successful assignment is an estimate of the score
trajectory. The percentages measure coverage of that subset. They do
not measure reviewer identification accuracy.

| Maximum difference | ICLR 2024 (2,611) | ICLR 2025 (5,659) |
| ---: | ---: | ---: |
| 0 | 1,378 (52.78%) | 2,344 (41.42%) |
| 1 | 2,217 (84.91%) | 4,205 (74.31%) |
| 2 | 2,537 (97.17%) | 5,224 (92.31%) |
| 5 | 2,610 (99.96%) | 5,657 (99.96%) |

For ICLR 2026, account for the [late-November 2025 score reset](https://blog.iclr.cc/2025/12/03/iclr-2026-response-to-security-incident/).
Analyze the periods on either side separately. The [original notice](https://openreview.net/forum?id=uAkexWJ7dW&noteId=ObG5ao5t4e)
is also on OpenReview. Preserve reviewer anonymity.

## Files used by the original study

The historical batch script expects dated JSON **arrays** in an
`iclr2025/` directory and a sibling `iclr2025.json` containing paper
metadata with reviewer keys. To prepare the two dated inputs locally,
convert one observation at a time.

```python
import json
from pathlib import Path

folder = Path("captures/iclr2025")
folder.mkdir(parents=True, exist_ok=True)
for name, date in [("nov.jsonl", "11212024"), ("jan.jsonl", "01222025")]:
    with open(name, encoding="utf-8") as source:
        records = [json.loads(line) for line in source if line.strip()]
    with (folder / f"iclr2025.{date}.json").open("x", encoding="utf-8") as out:
        json.dump(records, out)
```

For a full run, supply paths for `--root_folder` and `--output_folder`
and set `--year`. The two-file example above tests one paper. Reproducing
the original results also requires the study's full set of dates and
matching metadata. The plotting script uses local example paths at the
bottom of the file. Set those to your own input and output directories
before running it.

The generated file `iclrYYYY_threshold<k>_<n>_reviewers.json` records
the save threshold `k` and the number of paper records `n`. Each entry
has `id`, `title`, `tracing_score` and a `review` object keyed by the
paper's reviewer labels. Within **one** reconstructed reviewer, the
semicolon-separated numbers now run across **time**.

For the reviewer labeled `rVo8` on the example paper, the study's
endpoint representation gives rating `"5;6"` and confidence `"4;4"`.
The full trace retains the intervening observations, including repeated
values. The checked-in CLI sets `first_last_only` to true by default.
Omitting the flag still produces endpoints. The dated footprint CSVs
retain the intermediate values.

![A reconstructed reviewer footprint across dated captures](reviewer-footprint-example.jpg)

The [study](https://arxiv.org/abs/2510.13201) lists affiliations with
the University of Southern California, University of Cambridge, Stanford
University and Paper Copilot. See the [citation](../../README.md#research-and-citation)
for the timestamped ICLR subset.
