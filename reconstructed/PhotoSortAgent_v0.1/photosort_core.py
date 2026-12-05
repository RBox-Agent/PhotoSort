"""PhotoSort's filesystem engine. No AI dependencies; testable without model downloads."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif', '.tif', '.tiff'}
DEFAULT_CATEGORIES = [
    'Women', 'Men', 'Children', 'Cars', 'Motorcycles', 'Aircraft',
    'Planets', 'Space', 'Stars and Galaxies', 'Animals', 'Cats', 'Dogs',
    'Nature', 'Mountains', 'Oceans', 'Cities', 'Architecture', 'Anime',
    'Cartoons', 'Portraits', 'Fantasy', 'Robots', 'Technology', 'Food',
    'Sports', 'Fashion', 'Art', 'Landscapes', 'Other Vehicles'
]
REVIEW = 'Needs_Review'
OUTPUT = '_Organized'


def category_name(value: str) -> str:
    """Normalize a model/user suggestion to a safe, readable single folder."""
    text = unicodedata.normalize('NFKC', str(value or '')).strip()
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip(' ._')[:65]
    if text.lower() in {'', '.', '..', 'image', 'images', 'photo', 'photos', 'picture',
                         'pictures', 'unknown', 'misc', 'miscellaneous', 'general'}:
        return ''
    if text.upper() in {'CON','PRN','AUX','NUL','COM1','COM2','LPT1','LPT2'}:
        return ''
    if text.casefold() == REVIEW.casefold():
        return ''
    return text.title()


def parse_user_categories(value: str) -> list[str]:
    result, seen = [], set()
    for part in re.split(r'[,\n;]+', value or ''):
        cat = category_name(part)
        if cat and cat.casefold() not in seen:
            seen.add(cat.casefold())
            result.append(cat)
    return result


def list_pictures(folder: str | Path) -> list[Path]:
    root = Path(folder).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Source must be an existing directory.')
    result = []
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d.casefold() not in {OUTPUT.casefold(), '.photosort_meta'}
                         and not (Path(directory) / d).is_symlink())
        for name in sorted(names):
            item = Path(directory) / name
            if item.suffix.lower() in EXTENSIONS and not item.is_symlink():
                try:
                    if item.resolve().is_relative_to(root) and item.is_file():
                        result.append(item)
                except OSError:
                    continue
    return result


def meta_dir(folder: str | Path) -> Path:
    return Path(folder).resolve() / OUTPUT / '.photosort_meta'


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return fallback


def write_json(path: Path, content) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    with temp.open('w', encoding='utf-8') as fh:
        json.dump(content, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    temp.replace(path)


def file_signature(path: Path) -> str:
    stat = path.stat()
    return f'{stat.st_size}:{stat.st_mtime_ns}'


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _suggestions_from_result(value) -> list[str]:
    if isinstance(value, dict):
        value = value.get('subjects', [])
    if not isinstance(value, list):
        return []
    result = []
    for label in value:
        cat = category_name(label)
        if cat and cat not in result:
            result.append(cat)
    return result[:5]


def create_plan(folder: str | Path,
                classify: Callable[[Path, list[str]], list[tuple[str, float]]],
                user_categories: Iterable[str] = (),
                include_defaults: bool = True,
                discover: Callable[[Path], list[str]] | None = None,
                discover_min_count: int = 3,
                min_score: float = 0.19,
                min_margin: float = 0.015,
                progress: Callable[[int, int, str], None] | None = None) -> dict:
    """Three stages: inventory -> all discovery -> all classification. NO files moved."""
    root = Path(folder).expanduser().resolve(strict=True)
    pictures = list_pictures(root)
    if not pictures:
        raise ValueError('No supported pictures were found.')
    state = meta_dir(root)
    cache_path = state / 'discovery_cache.json'
    cache = read_json(cache_path, {}) if discover else {}
    suggestions = {}
    if discover:
        for index, path in enumerate(pictures, 1):
            relative = path.relative_to(root).as_posix()
            signature = file_signature(path)
            saved = cache.get(relative)
            if isinstance(saved, dict) and saved.get('signature') == signature:
                labels = saved.get('subjects', [])
            else:
                try:
                    labels = _suggestions_from_result(discover(path))
                except Exception as exc:
                    # Keep scanning. The classifier may still recognize the image.
                    labels = []
                cache[relative] = {'signature': signature, 'subjects': labels}
                if index % 20 == 0:
                    write_json(cache_path, cache)
            suggestions[relative] = labels
            if progress:
                progress(index, len(pictures), 'Discovering subjects')
        write_json(cache_path, cache)
    counts = Counter(label for labels in suggestions.values() for label in labels)
    candidates = [*(DEFAULT_CATEGORIES if include_defaults else []), *user_categories]
    # Only create AI-suggested categories if repeatedly seen, to prevent folder explosion.
    candidates += [name for name, count in counts.items() if count >= max(1, discover_min_count)]
    categories = []
    seen = set()
    for value in candidates:
        name = category_name(value)
        if name and name.casefold() not in seen:
            categories.append(name)
            seen.add(name.casefold())
    if not categories:
        raise ValueError('No usable categories available. Enable built-in categories or add some suggestions.')
    entries = []
    for index, path in enumerate(pictures, 1):
        classifier_error = None
        try:
            scores = classify(path, categories)
            scores = sorted([(category_name(c), float(score)) for c, score in scores
                             if category_name(c) in categories], key=lambda x: x[1], reverse=True)
        except Exception as exc:
            classifier_error = str(exc)[:250]
            scores = []
        best = scores[0] if scores else ('', 0.0)
        second = scores[1] if len(scores) > 1 else ('', 0.0)
        margin = best[1] - second[1]
        reason = ''
        if classifier_error:
            reason = 'image_could_not_be_classified: ' + classifier_error
        elif best[1] < min_score:
            reason = 'low_similarity'
        elif second[0] and margin < min_margin:
            reason = 'ambiguous_categories'
        label = REVIEW if reason else best[0]
        entries.append({
            'source': str(path), 'relative': path.relative_to(root).as_posix(),
            'signature': file_signature(path), 'category': label, 'reason': reason,
            'alternatives': [{'name': name, 'similarity': round(score, 4)}
                             for name, score in scores[:5]],
            'discovered_subjects': suggestions.get(path.relative_to(root).as_posix(), []),
            'destination': None
        })
        if progress:
            progress(index, len(pictures), 'Classifying pictures')
    plan = {
        'schema': 1, 'root': str(root), 'created': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'category_counts': dict(Counter(e['category'] for e in entries)),
        'discovered_categories': sorted(name for name, count in counts.items()
                                        if count >= max(1, discover_min_count)),
        'categories': categories, 'entries': entries
    }
    write_json(state / 'scan_plan.json', plan)
    return plan


def load_plan(folder: str | Path) -> dict | None:
    value = read_json(meta_dir(folder) / 'scan_plan.json', None)
    if isinstance(value, dict) and value.get('root') == str(Path(folder).expanduser().resolve()):
        return value
    return None


def _journal_path(root: Path, prefix: str) -> Path:
    directory = meta_dir(root) / 'journals'
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f'{prefix}_{time.strftime("%Y%m%d_%H%M%S")}_{os.getpid()}_{time.time_ns() % 1_000_000}.jsonl'


def _log(journal: Path, record: dict):
    with journal.open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + '\n')
        fh.flush()
        os.fsync(fh.fileno())


def _choose_destination(folder: Path, filename: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    candidate = folder / filename
    stem, ext = Path(filename).stem, Path(filename).suffix
    suffix = 2
    while candidate.exists():
        candidate = folder / f'{stem}__{suffix}{ext}'
        suffix += 1
    return candidate


def _move(root: Path, src: Path, category: str, journal: Path) -> Path:
    category = category_name(category) if category != REVIEW else REVIEW
    if not category:
        raise ValueError('Unsafe/empty category')
    out = root / OUTPUT
    src_real = src.resolve(strict=True)
    if not src_real.is_relative_to(root):
        raise ValueError('Source is outside selected folder')
    if src.is_symlink() or not src.is_file():
        raise ValueError('Source must be an ordinary file')
    dest = _choose_destination(out / category, src.name)
    checksum = sha256(src)
    record = {'source': str(src), 'destination': str(dest),
              'sha256': checksum, 'category': category}
    _log(journal, {'state': 'intent', **record})
    # Output stays inside source root so the rename is on the same filesystem.
    # No deletion of other files, and duplicate filenames get numbered.
    if dest.exists():
        raise FileExistsError(str(dest))
    src.rename(dest)
    _log(journal, {'state': 'done', **record})
    return dest


def apply_plan(folder: str | Path, plan: dict, progress=None) -> dict:
    root = Path(folder).expanduser().resolve(strict=True)
    if plan.get('root') != str(root):
        raise ValueError('Plan belongs to another source folder.')
    journal = _journal_path(root, 'organize')
    moved, skipped = 0, []
    for i, entry in enumerate(plan.get('entries', []), 1):
        if entry.get('destination'):
            continue
        src = Path(entry['source'])
        try:
            if not src.exists() or file_signature(src) != entry['signature']:
                raise ValueError('File missing or modified since scan')
            dest = _move(root, src, entry['category'], journal)
            entry['destination'] = str(dest)
            moved += 1
        except (OSError, ValueError) as exc:
            skipped.append({'source': str(src), 'error': str(exc)})
        # Persist plan after each move so interruptions don't lose gallery location.
        write_json(meta_dir(root) / 'scan_plan.json', plan)
        if progress:
            progress(i, len(plan['entries']), 'Moving pictures')
    return {'moved': moved, 'skipped': skipped, 'journal': str(journal)}


def reassign_review(folder: str | Path, entries: list[int], category: str) -> dict:
    root = Path(folder).expanduser().resolve(strict=True)
    plan = load_plan(root)
    if plan is None:
        raise ValueError('No saved scan plan')
    label = category_name(category)
    if not label:
        raise ValueError('Invalid category name')
    journal = _journal_path(root, 'review')
    moved, errors = 0, []
    for index in sorted(set(entries)):
        if not 0 <= index < len(plan['entries']):
            continue
        entry = plan['entries'][index]
        if entry['category'] != REVIEW or not entry.get('destination'):
            continue
        try:
            src = Path(entry['destination'])
            dest = _move(root, src, label, journal)
            entry.update({'category': label, 'destination': str(dest), 'reason': ''})
            moved += 1
            write_json(meta_dir(root) / 'scan_plan.json', plan)
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
    return {'moved': moved, 'errors': errors, 'journal': str(journal)}


def journals(folder: str | Path) -> list[Path]:
    return sorted((meta_dir(folder) / 'journals').glob('*.jsonl'), reverse=True)


def undo_journal(folder: str | Path, journal_path: str | Path) -> dict:
    root = Path(folder).expanduser().resolve(strict=True)
    journal = Path(journal_path).resolve(strict=True)
    if not journal.is_relative_to(meta_dir(root) / 'journals'):
        raise ValueError('Journal is outside the selected folder')
    undo_flag = journal.with_suffix('.undone')
    if undo_flag.exists():
        return {'restored': 0, 'skipped': ['Journal already undone']}
    records = [json.loads(line) for line in journal.read_text(encoding='utf8').splitlines() if line.strip()]
    # Include prepared operations whose target exists and source does not: crash recovery.
    items = {}
    for record in records:
        if record.get('state') in {'intent', 'done'}:
            items[(record['source'], record['destination'])] = record
    restored, skipped = 0, []
    plan = load_plan(root)
    for rec in reversed(list(items.values())):
        src = Path(rec['source'])
        dest = Path(rec['destination'])
        if not src.resolve().is_relative_to(root) or not dest.resolve().is_relative_to(root):
            skipped.append('Path outside root: ' + str(dest))
            continue
        if not dest.is_file():
            skipped.append('Moved file no longer exists: ' + str(dest))
            continue
        if src.exists():
            skipped.append('Original path is occupied: ' + str(src))
            continue
        if sha256(dest) != rec['sha256']:
            skipped.append('File changed; refusing to undo: ' + str(dest))
            continue
        src.parent.mkdir(parents=True, exist_ok=True)
        dest.rename(src)
        if plan:
            for entry in plan['entries']:
                if entry.get('destination') == str(dest):
                    entry['destination'] = str(src) if str(src) != entry['source'] else None
                    entry['category'] = REVIEW if 'review_' in journal.name else entry['category']
        restored += 1
    if plan:
        write_json(meta_dir(root) / 'scan_plan.json', plan)
    if not skipped:
        undo_flag.write_text(time.strftime('%Y-%m-%dT%H:%M:%S'), encoding='utf8')
    return {'restored': restored, 'skipped': skipped}
