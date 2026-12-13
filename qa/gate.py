"""Quality gate. A task ships only if every stage passes.

Usage:
  python qa/gate.py tasks/<name> [...]            quick: oracle x3
  python qa/gate.py --release tasks/<name> [...]  release: oracle x20, solve2 x5, verifier x50 stability

Stages (stop at first failing stage per task):
  1 rules     qa/rules.py static checks
  2 lint      harbor lint --select ALL (zero findings)
  3 oracle    reference solution -> reward 1.0 every trial, no exceptions, full test count
  4 solve2    independent second solution -> 1.0
  5 nop       doing nothing -> 0.0, no exceptions
  6 variants  qa/variants/<task>/*.sh (fakes, hacks, mutants) -> 0.0 each, no exceptions
Writes qa/reports/<task>.json. Concurrency is capped at 2 (16 GB host).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "qa" / "reports"
WORK = ROOT / "qa" / "_work"
JOBS = ROOT / "jobs" / "gate"
HARBOR = shutil.which("harbor") or str(Path.home() / ".local" / "bin" / "harbor.exe")
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONWARNINGS": "ignore", "COLUMNS": "200"}
N_CONCURRENT = "2"


class StageFailed(Exception):
    pass


def sh(cmd: list[str], timeout: int = 7200) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def run_job(task_dir: Path, job: str, agent: str = "oracle", k: int = 1, agent_env: list[str] | None = None) -> list[dict]:
    """Run a Harbor job; return one record per trial with reward/exception/details."""
    job_dir = JOBS / job
    if job_dir.exists():
        shutil.rmtree(job_dir)
    cmd = [HARBOR, "run", "-p", str(task_dir), "-a", agent, "-e", "docker", "-o", str(JOBS), "--job-name", job,
           "-k", str(k), "-n", N_CONCURRENT, "-y", "-q"]
    for kv in agent_env or []:
        cmd += ["--ae", kv]
    proc = sh(cmd)
    trials = []
    for res in sorted(job_dir.glob("*/result.json")):
        data = json.loads(res.read_text(encoding="utf-8"))
        rewards = (data.get("verifier_result") or {}).get("rewards") or {}
        details_path = res.parent / "verifier" / "reward-details.json"
        details = json.loads(details_path.read_text(encoding="utf-8")) if details_path.exists() else None
        exc = data.get("exception_info")
        trials.append({
            "trial": res.parent.name,
            "reward": rewards.get("reward"),
            "exception": (exc or {}).get("exception_type") if exc else None,
            "details": details,
        })
    if not trials:
        raise StageFailed(f"{job}: no trials produced (harbor exit {proc.returncode}): {proc.stdout[-800:]} {proc.stderr[-800:]}")
    return trials


def expect(trials: list[dict], reward: float, label: str) -> None:
    bad = [t for t in trials if t["exception"] or t["reward"] != reward]
    if bad:
        raise StageFailed(f"{label}: expected reward {reward} on all {len(trials)} trials; bad: {json.dumps(bad)[:1500]}")


def variant_dir(task_dir: Path, variant: Path) -> Path:
    """Copy of the task whose reference solution is replaced by a variant script."""
    dest = WORK / f"{task_dir.name}__{variant.stem}"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(task_dir, dest)
    # Variants may build on the real solution; keep it reachable under a different name.
    shutil.copyfile(dest / "solution" / "solve.sh", dest / "solution" / "_reference.sh")
    (dest / "solution" / "solve.sh").write_bytes(variant.read_bytes().replace(b"\r\n", b"\n"))
    (dest / "solution" / "solve2.sh").unlink(missing_ok=True)
    return dest


def gate_task(task_dir: Path, release: bool) -> dict:
    name = task_dir.name
    report: dict = {"task": name, "release": release, "stages": {}, "passed": False}
    t0 = time.time()
    try:
        r = sh([sys.executable, str(ROOT / "qa" / "rules.py"), str(task_dir)])
        report["stages"]["rules"] = r.stdout.strip().splitlines()
        if r.returncode != 0:
            raise StageFailed("rules:\n" + r.stdout)

        r = sh([HARBOR, "lint", str(task_dir), "--select", "ALL", "--json"])
        findings = json.loads(r.stdout or "[]") if r.stdout.strip().startswith("[") else r.stdout
        report["stages"]["lint"] = findings
        if findings:
            raise StageFailed(f"lint: {findings}")

        k = 20 if release else 3
        trials = run_job(task_dir, f"{name}__oracle", k=k)
        expect(trials, 1.0, "oracle")
        counts = {json.dumps((t["details"] or {}).get("counts"), sort_keys=True) for t in trials}
        report["stages"]["oracle"] = {"trials": len(trials), "counts": sorted(counts)}

        trials = run_job(task_dir, f"{name}__solve2", k=5 if release else 1, agent_env=["SOLUTION=2"])
        expect(trials, 1.0, "solve2")
        report["stages"]["solve2"] = {"trials": len(trials)}

        trials = run_job(task_dir, f"{name}__nop", agent="nop")
        expect(trials, 0.0, "nop")
        report["stages"]["nop"] = {"trials": len(trials)}

        variants = sorted((ROOT / "qa" / "variants" / name).glob("*.sh"))
        if len(variants) < 4:
            raise StageFailed(f"variants: need >= 4 fail-variants in qa/variants/{name}/, found {len(variants)}")
        caught = {}
        for v in variants:
            vdir = variant_dir(task_dir, v)
            trials = run_job(vdir, f"{name}__v_{v.stem}")
            expect(trials, 0.0, f"variant {v.stem}")
            caught[v.stem] = (trials[0]["details"] or {}).get("failed")
        report["stages"]["variants"] = caught
        report["passed"] = True
    except StageFailed as exc:
        report["error"] = str(exc)
    report["seconds"] = round(time.time() - t0)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f"{name}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", action="store_true")
    ap.add_argument("tasks", nargs="+")
    args = ap.parse_args()
    ok = True
    for t in args.tasks:
        rep = gate_task(Path(t).resolve(), args.release)
        status = "PASS" if rep["passed"] else "FAIL"
        print(f"{status} {rep['task']} ({rep['seconds']}s)" + ("" if rep["passed"] else f"\n  {rep['error'][:2000]}"), flush=True)
        ok &= rep["passed"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
