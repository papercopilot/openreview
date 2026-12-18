"""Reconstruct anonymous, paper-local reviewer score histories from dated OpenReview observations."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime
from functools import lru_cache
import hashlib
from http.client import IncompleteRead
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen
import zlib

import zstandard as zstd
from scipy.optimize import linear_sum_assignment

HUB = 'https://huggingface.co'
REPO = 'papercopilot/openreview'
# Only these earlier series have a validated matching rule. Other editions require labels.
SIGNATURES = {
    'iclr2024': ('confidence', 'correctness', 'technical_novelty'),
    'iclr2025': ('confidence', 'soundness', 'contribution', 'presentation'),
}
SCORES = (
    'rating',
    'confidence',
    'correctness',
    'technical_novelty',
    'empirical_novelty',
    'soundness',
    'contribution',
    'informativeness',
    'presentation',
    'clarity',
    'quality',
    'significance',
    'originality',
    'agreement',
    'thoroughness',
    'support',
    'context',
    'discussion',
)


def fetch(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=120) as response:
                return response.read()
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as exc:
            if attempt == 3 or getattr(exc, 'code', None) in (401, 403, 404):
                raise
            time.sleep(2**attempt)


def select_days(edition, names):
    """Use the last capture on each named day, including older .24 hour suffixes."""
    pattern = re.compile(re.escape(edition) + r'\.(\d{8})(?:\.(\d{2}))?\.jsonl(?:\.zst)?')
    days = {}
    for name in names:
        match = pattern.fullmatch(name)
        if not match:
            continue
        day = datetime.strptime(match[1], '%m%d%Y').date().isoformat()
        hour = int(match[2] or -1)
        if hour > 24:
            raise ValueError(f'Invalid hour in {name}')
        # Prefer the published compressed file when both encodings are present.
        days[day] = max(days.get(day, (-2, '')), (hour, name))
    if not days:
        raise ValueError(f'No dated JSONL files for {edition}. Check the venue code, year and folder.')
    return {day: days[day][1] for day in sorted(days)}


def compressed_lines(source, name):
    """Check the frame end explicitly. A truncated checksum can still yield valid JSON."""
    decoder = zstd.ZstdDecompressor().decompressobj()
    pending = b''
    for chunk in iter(lambda: source.read(65536), b''):
        while chunk:
            if decoder.eof:
                decoder = zstd.ZstdDecompressor().decompressobj()
            lines = (pending + decoder.decompress(chunk)).split(b'\n')
            pending = lines.pop()
            yield from lines
            chunk = decoder.unused_data
    if not decoder.eof:
        raise ValueError(f'Incomplete Zstandard frame in {name}')
    if pending:
        yield pending


def observations(venue, year, folder=None, revision=None):
    edition = f'{venue}{year}'
    prefix = f'venues/{venue}/{edition}/'
    if folder is not None:
        files = {p.name: p for p in folder.iterdir() if p.is_file()}
        pin = None
    else:
        suffix = f'/revision/{revision}' if revision else ''
        info = json.loads(fetch(f'{HUB}/api/datasets/{REPO}{suffix}?blobs=true'))
        pin = info['sha']
        if info['id'] != REPO or not re.fullmatch('[0-9a-f]{40}', pin) or (revision and revision != pin):
            raise ValueError('Unexpected OpenReview release')
        files = {
            f['rfilename'][len(prefix) :]: f
            for f in info['siblings']
            if f['rfilename'].startswith(prefix)
        }
    days = select_days(edition, files)
    print(f'{edition} · {len(days)} dates · {pin or folder}', file=sys.stderr)
    for i, (day, name) in enumerate(days.items(), 1):
        if folder is not None:
            source = files[name].open('rb')
        else:
            print(f'[{i}/{len(days)}] {name}', file=sys.stderr)
            blob = fetch(f'{HUB}/datasets/{REPO}/resolve/{pin}/{prefix}{name}')
            info = files[name]
            if info.get('lfs'):
                verified = hashlib.sha256(blob).hexdigest() == info['lfs']['sha256']
            else:
                verified = hashlib.sha1(b'blob %d\0' % len(blob) + blob).hexdigest() == info['blobId']
            if not verified:
                raise ValueError(f'Checksum mismatch for {name}')
            source = io.BytesIO(blob)
        with source:
            yield day, compressed_lines(source, name) if name.endswith('.zst') else source, pin


def parts(value):
    if isinstance(value, list):
        return tuple('' if x is None else str(x).strip() for x in value)
    return () if value is None or value == '' else tuple(x.strip() for x in str(value).split(';'))


def score(value, zero):
    if not value:
        return None
    x = float(value)
    if not math.isfinite(x) or (x == 0 and not zero):
        return None
    return int(x) if x.is_integer() else x


def reviews(row, edition):
    """Keep score slots aligned, including blanks, before assigning any reviewer label."""
    nullable = row.get('review_value_format') == 'nullable-v1'
    fields = {}
    for name in SCORES:
        if name not in row:
            continue
        zero = nullable or (name == 'rating' and edition == 'iclr2026')
        values = tuple(score(v, zero) for v in parts(row[name]))
        if any(v is not None for v in values):
            fields[name] = values
    labels = parts(row.get('reviewers'))
    if not fields:
        return ()
    n = max(map(len, fields.values()))
    if any(len(v) != n for v in fields.values()):
        raise ValueError(f'Unequal score columns for {row.get("id")}. Keep empty slots in each column.')
    counts = Counter(labels)
    result = []
    for i in range(n):
        scores = {k: v[i] for k, v in fields.items() if v[i] is not None}
        if not scores:
            continue
        # None marks an unlabelled export. An empty string marks a broken or repeated ID.
        label = None
        if any(labels):
            label = labels[i] if len(labels) == n and counts[labels[i]] == 1 else ''
        result.append((label, scores))
    return tuple(result)


def signature(scores, fields):
    # Later exports of the 2024 form renamed two dimensions.
    aliases = {'correctness': 'soundness', 'technical_novelty': 'contribution'}
    values = tuple(scores.get(k, scores.get(aliases.get(k))) for k in fields)
    return values if values and None not in values else None


@lru_cache(maxsize=16384)
def assign(observed, reference):
    """Keep only pairs common to every minimum-cost assignment, even with unequal counts."""
    if not observed or not reference:
        return {}
    matrix = [[sum(abs(a - b) for a, b in zip(x, y)) for y in reference] for x in observed]
    rows, cols = linear_sum_assignment(matrix)
    best = sum(matrix[i][j] for i, j in zip(rows, cols))
    matches = {}
    for i, j in zip(rows, cols):
        cost = matrix[i][j]
        matrix[i][j] = math.inf
        try:
            left, right = linear_sum_assignment(matrix)
            tied = math.isclose(sum(matrix[a][b] for a, b in zip(left, right)), best, abs_tol=1e-10)
        except ValueError:  # A single possible pairing can become infeasible.
            tied = False
        matrix[i][j] = cost
        matches[int(i)] = (None if tied else int(j), cost)
    return matches


def trace(edition, forum, dates, history, pin, limit):
    """Anchor unlabelled captures to the last scored day. Never link by slot alone."""
    fields = SIGNATURES.get(edition, ())
    names, tracks, unresolved = {}, {}, []
    anchor = max(history)
    reference = []
    for i, (label, scores) in enumerate(history[anchor]):
        if label == '':
            continue
        key = label or i
        names[key] = f'R{len(names) + 1}'
        vector = signature(scores, fields)
        if vector:
            reference.append((key, vector))
    for day, entries in history.items():
        vectors = {
            i: signature(scores, fields)
            for i, (label, scores) in enumerate(entries)
            if label is None and day != anchor
        }
        candidates = [i for i, v in vectors.items() if v]
        pairs = (
            assign(tuple(vectors[i] for i in candidates), tuple(v for _, v in reference))
            if candidates
            else {}
        )
        matched = {candidates[i]: pair for i, pair in pairs.items()}
        for i, (label, scores) in enumerate(entries):
            key, reason, cost = None, None, None
            if label:
                key, method = label, 'direct'
            elif label == '':
                reason = 'invalid_label'
            elif day == anchor:
                key, method = i, 'reference'
            elif not vectors[i]:
                reason = 'incomplete_signature'
            elif i not in matched:
                reason = 'unmatched'
            else:
                target, cost = matched[i]
                if target is None:
                    reason = 'ambiguous'
                elif cost > limit:
                    reason = 'above_limit'
                else:
                    key, method = reference[target][0], 'inferred'
            if reason:
                unresolved.append(dict(date=dates[day], reason=reason, scores=scores))
                continue
            name = names.setdefault(key, f'R{len(names) + 1}')
            if name not in tracks:
                tracks[name] = dict(method=[None] * len(dates), cost=[None] * len(dates), scores={})
            track = tracks[name]
            track['method'][day] = method
            track['cost'][day] = cost
            for k, value in scores.items():
                if k not in track['scores']:
                    track['scores'][k] = [None] * len(dates)
                track['scores'][k][day] = value
    ordered = {name: tracks[name] for name in names.values() if name in tracks}
    return dict(
        id=forum, edition=edition, revision=pin, dates=dates, reviewers=ordered, unresolved=unresolved
    )


def build(venue, year, sources, out, *, paper=None, limit=5):
    """Partition slim observations by paper so even full editions fit on a laptop."""
    if out.exists() or out.is_symlink():
        raise FileExistsError(f'Choose a new output path. {out} already exists.')
    dates, counts = [], Counter()
    edition = f'{venue}{year}'
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        # Each file holds a fraction of all papers, with all dates for that fraction.
        buckets = [root / str(i) for i in range(1 if paper else 64)]
        for day, stream, pin in sources:
            daily = {}
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                forum = row['id']
                if not isinstance(forum, str) or not forum:
                    raise ValueError(f'Missing forum ID on {day}')
                if paper and forum != paper:
                    continue
                entries = reviews(row, edition)
                if not entries:
                    continue
                if forum in daily:
                    if daily[forum] != entries:
                        raise ValueError(f'Conflicting scores for {forum} on {day}')
                    counts['duplicate_rows'] += 1
                else:
                    daily[forum] = entries
            with ExitStack() as stack:
                writers = [stack.enter_context(p.open('a', encoding='utf-8')) for p in buckets]
                for forum, entries in daily.items():
                    bucket = zlib.crc32(forum.encode()) % len(writers)
                    print(
                        json.dumps((forum, len(dates), entries), separators=(',', ':')),
                        file=writers[bucket],
                    )
            dates.append(day)
        if not dates:
            raise ValueError('No dated observations found.')
        with (root / 'result').open('w', encoding='utf-8') as dest:
            for path in buckets:
                papers = defaultdict(dict)
                with path.open(encoding='utf-8') as source:
                    for line in source:
                        forum, index, scores = json.loads(line)
                        papers[forum][index] = scores
                for forum, history in sorted(papers.items()):
                    result = trace(edition, forum, dates, history, pin, limit)
                    counts['papers'] += 1
                    counts['unresolved'] += len(result['unresolved'])
                    for track in result['reviewers'].values():
                        counts.update(m for m in track['method'] if m)
                    print(json.dumps(result, allow_nan=False, separators=(',', ':')), file=dest)
                path.unlink()
        if not counts['papers']:
            raise ValueError('No review scores found for this selection.')
        os.link(root / 'result', out)
    total = counts['direct'] + counts['inferred'] + counts['unresolved']
    linked = counts['direct'] + counts['inferred']
    summary = {
        k: counts[k]
        for k in ('papers', 'direct', 'inferred', 'reference', 'unresolved', 'duplicate_rows')
    }
    return dict(dates=len(dates), revision=pin, **summary, coverage=linked / total if total else None)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--venue', required=True, help='Venue folder, e.g. iclr or nips')
    cli.add_argument('--year', required=True, type=int)
    cli.add_argument('--out', type=Path, required=True, help='New JSON Lines file')
    cli.add_argument('--paper', help='Only this forum ID')
    cli.add_argument(
        '--max-cost', type=float, default=5, help='Largest inferred match distance (default 5)'
    )
    source = cli.add_mutually_exclusive_group()
    source.add_argument('--input', type=Path, help='Local folder of dated .jsonl.zst or .jsonl files')
    source.add_argument('--revision', help='Pin the public OpenReview dataset to this commit')
    args = cli.parse_args()
    if not re.fullmatch('[a-z0-9_-]+', args.venue) or not 1000 <= args.year <= 9999:
        cli.error('Expected a venue folder code and a four-digit year')
    if args.revision is not None and not re.fullmatch('[0-9a-f]{40}', args.revision):
        cli.error('Expected a 40-character revision')
    if not math.isfinite(args.max_cost) or args.max_cost < 0:
        cli.error('Expected a nonnegative matching cost')
    try:
        sources = observations(args.venue, args.year, args.input, args.revision)
        summary = build(args.venue, args.year, sources, args.out, paper=args.paper, limit=args.max_cost)
    except (OSError, KeyError, ValueError, zstd.ZstdError) as exc:
        cli.error(str(exc))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
