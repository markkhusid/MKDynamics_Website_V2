"""Content-addressed simulation cache and reproducible result manifests."""
from dataclasses import asdict
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
from importlib.metadata import version


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


@lru_cache(maxsize=16)
def _identity(path, size, modified):
    exe = Path(path)
    version = 'unavailable'
    try:
        if os.name == 'nt':
            quoted = str(exe).replace("'", "''")
            result = subprocess.run(['powershell', '-NoProfile', '-Command',
                f"(Get-Item -LiteralPath '{quoted}').VersionInfo.FileVersion"],
                capture_output=True, text=True, timeout=15,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            version = result.stdout.strip() or version
        else:
            result = subprocess.run([str(exe), '--version'], capture_output=True, text=True, timeout=5)
            version = (result.stdout or result.stderr).strip()[:200] or version
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {'path': str(exe), 'version': version, 'sha256': digest(exe)}


def simulator_identity(exe):
    exe = Path(exe).resolve()
    stat = exe.stat()
    return _identity(str(exe), stat.st_size, stat.st_mtime_ns)


def simulation_key(deck, exe):
    deck = Path(deck)
    support = {p.name: digest(p) for p in sorted(deck.parent.iterdir())
               if p.is_file() and p.suffix.lower() in ('.sub', '.lib', '.inc', '.asy')}
    # Follow referenced libraries too, including dependencies outside the deck directory.
    visited = set()
    def dependencies(path):
        path = path.resolve()
        if path in visited:
            return
        visited.add(path)
        for match in re.finditer(r'^\s*\.(include|inc|lib)\s+(?:"([^"]+)"|([^\s]+))',
                                 path.read_text(encoding='utf-8', errors='replace'), re.I | re.M):
            name = match.group(2) or match.group(3)
            dependency = path.parent / name
            if dependency.is_file():
                key = dependency.name if dependency.parent.resolve() == deck.parent.resolve() else str(dependency.resolve())
                support[key] = digest(dependency)
                dependencies(dependency)
            elif match.group(1).lower() != 'lib' or Path(name).suffix:
                raise FileNotFoundError(f'Cannot fingerprint simulation dependency: {dependency}')
    dependencies(deck)
    record = {'schema': 1, 'deck_sha256': digest(deck), 'models': support,
              'simulator': simulator_identity(exe)}
    key = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return key, record


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)


def read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def context(p, settings=None):
    root = Path(__file__).resolve().parents[1]
    sources = {f.name: digest(f) for f in sorted((root / 'surge_stopper_design').glob('*.py'))}
    models = {str(f.relative_to(root)): digest(f) for f in sorted((root / 'models').rglob('*.sub'))}
    notebook = (settings or {}).get('notebook')
    if notebook:
        nb = json.loads((root / 'notebooks' / notebook).read_text(encoding='utf-8'))
        sources['notebook_sources'] = hashlib.sha256(json.dumps(
            [(c['cell_type'], c['source']) for c in nb['cells']], sort_keys=True).encode()).hexdigest()
    record = {'parameters': asdict(p), 'settings': settings or {}, 'code': sources, 'models': models,
              'python': platform.python_version(),
              'packages': {name: version(name) for name in ('numpy', 'pandas', 'matplotlib')}}
    record['fingerprint'] = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    return record


def save_result(frame, path, p, settings=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    record = context(p, settings)
    record.update(created_utc=stamp(), data_sha256=digest(path), rows=len(frame),
                  simulation_runs=frame.attrs.get('simulation_runs', []))
    write_json(path.with_suffix('.metadata.json'), record)


def result_status(path, p, settings=None):
    path = Path(path)
    if not path.exists():
        return 'NOT RUN'
    meta = path.with_suffix('.metadata.json')
    if not meta.exists():
        return 'UNVERIFIED: no input manifest'
    try:
        record = read_json(meta)
        if record['data_sha256'] != digest(path):
            return 'STALE: data changed'
        if record['fingerprint'] != context(p, settings)['fingerprint']:
            return 'STALE: inputs, settings, model, or code changed'
        for run in record.get('simulation_runs', []):
            identity = run.get('simulator', {})
            if identity and simulator_identity(identity['path']) != identity:
                return 'STALE: simulator changed'
        return 'CURRENT: ' + record['created_utc']
    except (OSError, ValueError, KeyError):
        return 'UNVERIFIED: manifest or simulator unavailable'


def record_notebook_run(p, settings, result_files=()):
    from .reporting import design_checks
    root = Path(__file__).resolve().parents[1]
    record = context(p, settings)
    record.update(created_utc=stamp(),
                  results={Path(f).name: result_status(f, p, settings) for f in result_files},
                  design_checks=design_checks(p).to_dict(orient='records'))
    destination = root / 'results' / 'runs' / (Path(settings['notebook']).stem + '.json')
    write_json(destination, record)
    return destination
