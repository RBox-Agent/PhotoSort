"""Verify downloaded wheels against PyPI SHA-256 metadata, then write pip hash lock.

No third-party dependencies. Offline re-runs reuse cached publisher metadata AND
re-hash every wheel. Cache is only populated after a successful PyPI lookup.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def wheel_info(filename):
    # Wheel names: distribution-version(-build)?-python-abi-platform.whl
    # For PyPI naming, underscores/hyphens normalize to the same project key.
    if not filename.endswith('.whl'):
        raise ValueError('Not a wheel: ' + filename)
    bits = filename[:-4].split('-')
    if len(bits) < 5:
        raise ValueError('Malformed wheel name: ' + filename)
    return re.sub(r'[-_.]+', '-', bits[0]).lower(), bits[1]


def file_hash(path):
    value = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def fetch_json(name, version, timeout=90, attempts=6, sleep=time.sleep):
    url = f'https://pypi.org/pypi/{name}/{version}/json'
    failure = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'PhotoSortAgent-HashVerifier/1.0'})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            failure = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code in {400, 401, 403, 404}:
                raise RuntimeError(f'Cannot validate package {name} {version}: HTTP {exc.code}') from exc
            if attempt < attempts:
                seconds = min(4 * attempt, 20)
                print(f'[RETRY] PyPI {name} {version} attempt {attempt}/{attempts}: {exc}; retry in {seconds}s', flush=True)
                sleep(seconds)
    raise RuntimeError(f'PyPI metadata unavailable for {name}=={version} after {attempts} tries: {failure}')


def verify(wheel_dir, cache_dir, lock_path, fetch=fetch_json):
    wheel_dir = Path(wheel_dir)
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    wheels = sorted(wheel_dir.glob('*.whl'))
    if not wheels:
        raise RuntimeError('No .whl files found; pip download did not finish.')
    locked = []
    for index, wheel in enumerate(wheels, 1):
        project, version = wheel_info(wheel.name)
        key = f'{project}-{version}.json'
        meta_file = cache_dir / key
        manifest = None
        if meta_file.exists():
            try:
                manifest = json.loads(meta_file.read_text(encoding='utf8'))
            except (OSError, ValueError):
                pass
        if manifest is None:
            manifest = fetch(project, version)
            temp = meta_file.with_suffix('.json.tmp')
            temp.write_text(json.dumps(manifest), encoding='utf8')
            temp.replace(meta_file)
        matched = next((file for file in manifest.get('urls', [])
                        if file.get('filename') == wheel.name), None)
        if matched is None:
            raise RuntimeError(f'PyPI release metadata does not list {wheel.name}')
        known = matched.get('digests', {}).get('sha256')
        if not known or not re.fullmatch('[a-fA-F0-9]{64}', known):
            raise RuntimeError('No valid publisher SHA-256 for ' + wheel.name)
        actual = file_hash(wheel)
        if actual.lower() != known.lower():
            raise RuntimeError(f'INTEGRITY FAILURE: {wheel.name} expected {known} but got {actual}')
        locked.append((project, version, known.lower()))
        print(f'[SHA256 VERIFIED {index}/{len(wheels)}] {wheel.name}', flush=True)
    if len({p for p, _, _ in locked}) != len(locked):
        raise RuntimeError('Multiple versions for a package detected in wheelhouse; delete wheelhouse and retry.')
    text = '# Resolved from PyPI, verified SHA-256 per wheel; generated locally.\n'
    text += '\n'.join(f'{p}=={v} --hash=sha256:{h}' for p, v, h in locked) + '\n'
    lock_path = Path(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = lock_path.with_suffix('.tmp')
    tmp.write_text(text, encoding='utf8')
    tmp.replace(lock_path)
    return len(locked)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--wheels', required=True)
    parser.add_argument('--cache', required=True)
    parser.add_argument('--lock', required=True)
    args = parser.parse_args()
    try:
        count = verify(args.wheels, args.cache, args.lock)
        print(f'[OK] {count} wheels verified against publisher metadata; hash lock written')
    except Exception as exc:
        print('[ERROR] Integrity/metadata check failed: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
