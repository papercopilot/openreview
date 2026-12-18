"""Plot one paper's daily reviewer scores from reviewer_fingerprints.py output."""

import argparse
from datetime import date
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

COLORS = {
    'rating': '#d64545',
    'confidence': '#e38910',
    'soundness': '#15946b',
    'contribution': '#2871c6',
    'presentation': '#8053ae',
}


def paper(path, forum):
    with path.open(encoding='utf-8') as source:
        for line in source:
            row = json.loads(line)
            if row['id'] == forum:
                return row
    raise ValueError(f'No paper with forum ID {forum} in {path}')


def plot(row):
    days = [date.fromisoformat(d) for d in row['dates']]
    tracks = row['reviewers']
    if not tracks:
        raise ValueError('No reviewer trajectories. Check the unresolved observations.')
    figure = plt.figure(figsize=(12, 8))
    ax = figure.add_subplot(projection='3d')
    # Actual calendar spacing. Leave missing and unresolved values as gaps.
    x = [(day - days[0]).days for day in days]
    labels = {}
    palette = iter(plt.get_cmap('tab20').colors[1::2])
    for i, track in enumerate(tracks.values()):
        for name, scores in track['scores'].items():
            if name not in labels:
                labels[name] = COLORS[name] if name in COLORS else next(palette, 'gray')
                label = name.replace('_', ' ').capitalize()
            else:
                label = None
            z = [v if v is not None else float('nan') for v in scores]
            ax.plot(
                x,
                [i] * len(x),
                z,
                color=labels[name],
                label=label,
                marker='o',
                linewidth=1.6,
                markersize=3.2,
            )
    # Avoid overlapping tick labels when captures are irregularly spaced.
    ticks = [0]
    for day in x[1:-1]:
        if day - ticks[-1] >= x[-1] / 5 and x[-1] - day >= x[-1] / 6:
            ticks.append(day)
    if x[-1]:
        ticks.append(x[-1])
    ax.set_xticks(ticks, [days[x.index(d)].strftime('%b %d\n%Y') for d in ticks])
    ax.set_yticks(range(len(tracks)), list(tracks))
    ax.zaxis.set_major_locator(MaxNLocator(nbins=6))
    ax.set_zlabel('Score')
    ax.set_box_aspect((2.1, 1.1, 1))
    ax.view_init(elev=25, azim=-64)
    figure.suptitle(f'{row["edition"].upper()}   /   {row["id"]}', fontsize=16, y=0.96)
    figure.legend(
        loc='upper center', bbox_to_anchor=(0.5, 0.92), ncol=min(len(labels), 6), frameon=False
    )
    figure.text(
        0.5,
        0.03,
        f'{len(days)} capture dates    ·    {len(row["unresolved"])} unresolved reviews omitted',
        ha='center',
    )
    figure.subplots_adjust(top=0.92, bottom=0.09)
    return figure


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', required=True, type=Path, help='Fingerprint JSON Lines file')
    cli.add_argument('--paper', required=True, help='OpenReview forum ID')
    cli.add_argument('--out', type=Path, help='Save a PNG instead of opening an interactive plot')
    args = cli.parse_args()
    try:
        chart = plot(paper(args.input, args.paper))
        if args.out:
            with args.out.open('xb') as dest:
                chart.savefig(dest, format='png', dpi=160)
        else:
            plt.show()
    except (OSError, KeyError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    main()
