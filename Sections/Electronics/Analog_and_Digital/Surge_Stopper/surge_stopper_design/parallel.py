"""Per-job progress for analytical loops and SPICE batches."""

from __future__ import annotations

import os
import sys
import time
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Sequence, TypeVar

T = TypeVar("T")


def _print(msg: str) -> None:
    print(msg, flush=True)


def cpu_count() -> int:
    return int(os.cpu_count() or 2)


def resolve_workers(
    max_workers: int | None,
    n_jobs: int,
    *,
    cap: int = 4,
    env_var: str = "LED_SPICE_WORKERS",
    leave_one_free: bool = True,
) -> int:
    n_jobs = max(1, int(n_jobs))
    if max_workers is not None:
        return max(1, min(int(max_workers), n_jobs))
    env = os.environ.get(env_var, "").strip()
    if env.isdigit():
        return max(1, min(int(env), n_jobs))
    cpu = cpu_count()
    budget = max(1, cpu - 1) if leave_one_free else max(1, cpu)
    return max(1, min(n_jobs, cap, budget))


def _try_tqdm(total: int, desc: str):
    try:
        from tqdm import tqdm
    except ImportError:
        return None
    return tqdm(total=total, desc=desc, file=sys.stdout, leave=True)


def _fmt_s(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    return f"{seconds / 60:.1f}m"


def _eta(done: int, n: int, wall: float) -> str:
    if done <= 0:
        return "?"
    remain = wall * (n - done) / done
    return _fmt_s(remain)


@dataclass
class JobOutcome:
    name: str
    ok: bool
    elapsed_s: float
    detail: str = ""
    error: str = ""


@dataclass
class ParallelReport:
    desc: str
    engine: str
    n_jobs: int
    n_workers: int
    n_ok: int
    n_fail: int
    wall_s: float
    outcomes: list[JobOutcome] = field(default_factory=list)

    def summary_line(self) -> str:
        return (
            f"{self.engine}: {self.n_ok} ok, {self.n_fail} failed, "
            f"{self.n_jobs} jobs, {_fmt_s(self.wall_s)}"
        )


class JobProgress:
    """Sequential status. Large N prints heartbeats; small N prints every job."""

    def __init__(
        self,
        n: int,
        *,
        desc: str,
        engine: str = "analytical",
        verbose: bool = True,
        log_each_max: int = 32,
    ) -> None:
        self.n = max(0, int(n))
        self.desc = desc
        self.engine = engine
        self.verbose = bool(verbose)
        self.log_each = self.verbose and self.n <= int(log_each_max)
        self.n_ok = 0
        self.n_fail = 0
        self.done = 0
        self._t0 = time.perf_counter()
        self._item_t0 = self._t0
        self._bar = None
        self.outcomes: list[JobOutcome] = []
        if self.n <= 0 or not self.verbose:
            return
        _print("")
        _print("-" * 72)
        _print(f"  {desc}")
        _print(f"  {engine}  jobs={self.n}")
        _print("-" * 72)
        if not self.log_each:
            self._bar = _try_tqdm(self.n, desc)

    def start(self, name: str) -> None:
        self._item_t0 = time.perf_counter()

    def finish(self, name: str, *, ok: bool = True, detail: str = "", error: str = "") -> None:
        elapsed = time.perf_counter() - self._item_t0
        self.done += 1
        if ok:
            self.n_ok += 1
        else:
            self.n_fail += 1
        self.outcomes.append(JobOutcome(name, ok, elapsed, detail, error))
        if self.n <= 0 or not self.verbose:
            return
        wall = time.perf_counter() - self._t0
        mark = "OK  " if ok else "FAIL"
        metric = detail if ok else (error.splitlines()[0] if error else "error")
        line = (
            f"  {self.done:>4d}/{self.n}  {mark}  {name:<18s}  "
            f"{_fmt_s(elapsed):>7s}  ETA {_eta(self.done, self.n, wall):>7s}  {metric}"
        )
        if self._bar is not None:
            self._bar.update(1)
            self._bar.set_postfix_str(metric[:60], refresh=True)
            if not ok:
                self._bar.write(line, file=sys.stdout)
        elif self.log_each or not ok:
            _print(line)
        elif self.done == self.n or self.done % max(1, self.n // 8) == 0:
            _print(f"  {self.done}/{self.n}  ok={self.n_ok} fail={self.n_fail}  {metric}")

    def close(self) -> ParallelReport:
        wall = time.perf_counter() - self._t0
        if self._bar is not None:
            self._bar.close()
            self._bar = None
        report = ParallelReport(
            desc=self.desc,
            engine=self.engine,
            n_jobs=self.n,
            n_workers=1,
            n_ok=self.n_ok,
            n_fail=self.n_fail,
            wall_s=wall,
            outcomes=self.outcomes,
        )
        if self.n > 0 and self.verbose:
            _print("-" * 72)
            _print("  " + report.summary_line())
            _print("-" * 72)
        return report


def run_parallel(
    fn: Callable[[dict], dict],
    jobs: Sequence[dict],
    *,
    max_workers: int | None = None,
    desc: str = "jobs",
    engine: str = "spice",
    verbose: bool = True,
    cap: int = 4,
    env_var: str = "LED_SPICE_WORKERS",
    progress_interval_s: float = 1.0,
) -> tuple[list[Any], ParallelReport]:
    if progress_interval_s <= 0:
        raise ValueError("progress_interval_s must be positive")
    n = len(jobs)
    workers = resolve_workers(max_workers, n, cap=cap, env_var=env_var)
    results: list[Any] = [None] * n
    outcomes: list[JobOutcome | None] = [None] * n
    t0 = time.perf_counter()
    if verbose:
        _print("")
        _print("-" * 72)
        _print(f"  {desc}")
        _print(f"  {engine}  jobs={n}  workers={workers}")
        _print("-" * 72)
    bar = _try_tqdm(n, desc) if verbose else None
    n_ok = n_fail = 0
    active: dict[int, float] = {}
    started: set[int] = set()
    state_lock = threading.Lock()

    def _refresh() -> None:
        if not verbose:
            return
        now = time.perf_counter()
        with state_lock:
            running = list(active.items())
            queued = n - len(started)
        status = "; ".join(
            f"{jobs[i].get('name', i)} running {_fmt_s(now - since)}"
            for i, since in running
        )
        status = f"{len(running)} running, {queued} queued" + (f" | {status}" if status else "")
        if bar is not None:
            bar.set_postfix_str(status, refresh=True)
        else:
            _print(f"  {n_ok + n_fail}/{n} finished | {status}")

    def _run(index: int, job: dict) -> tuple[int, dict]:
        with state_lock:
            active[index] = time.perf_counter()
            started.add(index)
        try:
            out = fn(job)
            out = dict(out)
            out.setdefault("ok", True)
            return index, out
        except Exception as exc:  # noqa: BLE001
            return index, {"ok": False, "error": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"}

    def _completed() -> Iterable[tuple[int, dict]]:
        # Even one worker uses a thread so status refreshes while it runs.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending = {pool.submit(_run, i, job) for i, job in enumerate(jobs)}
            _refresh()
            while pending:
                done, pending = wait(
                    pending, timeout=progress_interval_s, return_when=FIRST_COMPLETED
                )
                for fut in done:
                    yield fut.result()
                _refresh()

    for index, out in _completed():
        with state_lock:
            elapsed = time.perf_counter() - active.pop(index)
        ok = bool(out.get("ok", True))
        err = str(out.get("error", ""))
        detail = str(out.get("detail", ""))
        name = str(out.get("name", jobs[index].get("name", index)))
        if ok:
            n_ok += 1
            results[index] = out.get("value", out)
        else:
            n_fail += 1
        outcomes[index] = JobOutcome(name, ok, elapsed, detail, err)
        if verbose:
            if bar is not None:
                bar.update(1)
            if n <= 32 or not ok:
                mark = "OK  " if ok else "FAIL"
                _print(f"  {mark}  {name:<24s}  {detail if ok else err.splitlines()[0]}")
    if bar is not None:
        bar.close()
    wall = time.perf_counter() - t0
    ordered = [o if o is not None else JobOutcome("?", False, 0.0, "", "missing") for o in outcomes]
    report = ParallelReport(desc, engine, n, workers, n_ok, n_fail, wall, ordered)
    if verbose:
        _print("-" * 72)
        _print("  " + report.summary_line())
        _print("-" * 72)
    return results, report
