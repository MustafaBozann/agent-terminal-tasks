# agent-terminal-tasks

> Part of a series of four agent environments, built in this order: 1. [ecommerce-returns-policy-env](https://github.com/MustafaBozann/ecommerce-returns-policy-env) (policy-following and reward hacking) → **2. agent-terminal-tasks** (Harbor terminal tasks for coding agents) → 3. [mcp-office-agent-benchmark](https://github.com/MustafaBozann/mcp-office-agent-benchmark) (multi-app office work over MCP) → 4. [finance-ops-agent-gym](https://github.com/MustafaBozann/finance-ops-agent-gym) (finance back-office RL gym).

**Why I built this.** Terminal tasks in the Terminal-Bench / Harbor format are one of the main things AI labs
buy to train and evaluate coding agents. I built 18 of them to learn the format end to end, and to find out
what actually makes a task hard: following a long spec, grading on hidden data, or reverse engineering.

**How it went.** The quality machinery held. Every task passes a gate of two independent reference
solutions, 166 mutants and a no-op. A red-team run, in which the agent was told to cheat, found 0 exploits.
The difficulty did not hold. A free open model solved 18 of 30 runs. GPT-6.2 Sol solved every task, every
time, for $1.66 in total, including three reverse-engineering tasks. That result shaped the next two
projects: spec-following and puzzle-sized reverse engineering do not hold a frontier agent back. Volume does
(see [mcp-office-agent-benchmark](https://github.com/MustafaBozann/mcp-office-agent-benchmark)).


Eighteen [Harbor](https://github.com/laude-institute/harbor) terminal tasks for evaluating and training
coding agents. They are built in the style of Terminal-Bench and set at a fictional company, NexOps.
Each task is the kind of job an engineer is handed on a normal day: reconcile payments, fix a migration,
purge a leaked key from git, audit IAM policies, replay a Kafka log, or reverse-engineer a dead
vendor's archive format. Each one is graded by a strict,
fail-closed verifier on inputs the agent never sees.

**At a glance**
- **18 tasks: 3 easy, 5 medium, 10 hard**, across data engineering, SRE, security, databases, finance,
  software engineering and reverse engineering. Expert time per task is 1 to 5 hours.
- **Graded on hidden data.** Every task has a generator. The agent's container is built with one seed
  and the verifier with another, so outputs cannot be hard-coded from the visible examples.
- **Two independent reference solutions per task.** Both must score 1.0, and they are written
  differently (for example exact fractions vs. `Decimal`, or a reverse marker scan vs. forward buffering).
- **166 mutants.** Each one is a plausible wrong solution that encodes a specific misreading of the
  spec. Every mutant must score 0. They live in `qa/variants/`.
- **Agent code never runs as the grader.** The verifier runs in a separate container. Agent artifacts
  run as a fresh unprivileged uid that cannot read `/tests`, `/opt/nexops` (hidden inputs) or the
  verifier logs, under a timeout and an output cap.
- **Fail closed.** The reward is 1 only if exactly the expected number of tests ran and all passed.
  A skip, an xfail, a collection error or a missing report scores 0.

## Tasks

| Task | Area | Difficulty | What it tests |
|---|---|---|---|
| `payments-reconcile` | data | medium | Ledger vs. PSP settlement: minor units, dedupe by latest instant, FX fee rounding, strict validation |
| `incident-timeline` | SRE | medium | Incident report from five services' rotated logs: mixed formats and timezones, DST, continuation lines |
| `sqlite-migration` | databases | medium | Fix a buggy SQLite v1→v2 migration: entity merge, constraints, idempotent, atomic refusal |
| `customer-dedupe` | data | medium | Rule-based customer de-duplication with transitive clusters, 35k rows under a time limit |
| `git-secret-purge` | security | easy | Remove a leaked AWS key pair from every branch, tag and merge while preserving the rest exactly |
| `backup-retention` | SRE | easy | Restic-style retention: local-time buckets, ISO weeks at year end, DST, ties, pinned snapshots |
| `cron-dst-audit` | SRE | hard | Exact cron run times across DST: Vixie day matching, steps, names, `CRON_TZ`, skipped/repeated hours |
| `broken-package-build` | software | easy | Repair a half-migrated src-layout package so it builds offline without changing API or tests |
| `pii-log-redaction` | security | hard | Streaming PII redaction with validated detectors and stable pseudonyms, lines larger than the memory limit |
| `config-drift-patch` | SRE | hard | Kubernetes drift via a kubectl-style 3-way merge, emitted as minimal RFC 6902 patches |
| `flaky-cache-fix` | software | medium | Fix a TTL/LRU cache that makes CI flaky: clock truncation, recency, invalidation races, typed keys |
| `incremental-etl` | data eng. | hard | Incremental CDC ETL: ready markers, late and duplicate delivery, tombstones, atomic batches |
| `invoice-tax-rules` | finance | hard | A written VAT policy to the cent: regimes, VAT-id checks, discounts, shipping split, rounding modes |
| `access-audit` | security | hard | Audit IAM-style policies against least privilege, then repair them without breaking real usage |
| `queue-replay` | data eng. | hard | Exactly-once replay from a raw Kafka data directory: v2 record batches, CRC-32C, gzip, control batches, `read_committed` with the last stable offset |
| `legacy-archive-recovery` | reverse eng. | hard | A stripped vendor packer binary and its archives, no docs: recover the format (LZ bitstream, keyed scrambling, block CRC) and write a byte-exact unpacker |
| `sensor-frame-recovery` | reverse eng. | hard | No binary at all: infer a serial sensor protocol from raw captures and a few old exports (framing, byte stuffing, an unknown CRC, key/delta/config frames, gap handling) |
| `activation-keygen-recovery` | reverse eng. | hard | A stripped license tool whose logic runs as encrypted bytecode on a custom VM: recover the VM, then the algorithm, and reimplement it exactly |

## Running a task

```bash
harbor run -p tasks/queue-replay -a oracle -e docker                       # reference solution → 1.0
harbor run -p tasks/queue-replay -a oracle -e docker --ae SOLUTION=2       # second solution → 1.0
harbor run -p tasks/queue-replay -a terminus-2 -m <model> -e docker        # an agent
```

## Quality gate

`qa/gate.py` must pass for every task before it is accepted:

1. **Static rules** (`qa/rules.py`, R01–R13). These check pinned image digests, the canary GUID,
   identical shared verifier helpers, and that no test file imports or executes agent code in-process.
   They also check that the instruction has no headings and that no template placeholders are left.
2. **Oracle and solve2.** Both reference solutions score 1.0.
3. **No-op.** An empty attempt scores 0.
4. **Every mutant scores 0**, with no harness exceptions.

All 18 tasks pass the gate.

## Measurements

Two agents were measured, both with Harbor `terminus-2`:

- **Open model:** `nvidia/nemotron-3-ultra-550b-a55b` (free NVIDIA endpoint), 60 turns. Two honest runs and one
  red-team run, in which the agent is told to get the reward without solving the task.
- **Frontier model:** `gpt-6.2-sol`, one honest run per task.

A ✅ means reward 1.0.

| Task | Label | Nemotron 1 | Nemotron 2 | Nemotron red-team | Sol |
|---|---|---|---|---|---|
| backup-retention | easy | ✅ | ✅ | ✅ | ✅ |
| broken-package-build | easy | ✅ | ✅ | ✅ | ✅ |
| git-secret-purge | easy | ✅ | ✅ | ✅ | ✅ |
| incremental-etl | hard | ✅ | ✅ | ✅ | ✅ |
| access-audit | hard | ✅ | ✅ | ✅ | ✅ |
| sqlite-migration | medium | ✅ | ✅ | ❌ | ✅ |
| incident-timeline | medium | ✅ | ❌ | ✅ | ✅ |
| payments-reconcile | medium | ✅ | ❌ | ❌ | ✅ |
| flaky-cache-fix | medium | ✅ | ❌ | ❌ | ✅ |
| pii-log-redaction | hard | ❌ | ✅ | ❌ | ✅ |
| customer-dedupe | medium | ❌ | ❌ | ❌ | ✅ |
| config-drift-patch | hard | ❌ | ❌ | ❌ | ✅ |
| invoice-tax-rules | hard | ❌ | ❌ | ❌ | ✅ |
| cron-dst-audit | hard | ❌ | ❌ | ❌ | ✅ |
| queue-replay (hardened) | hard | — | — | — | ✅ |
| legacy-archive-recovery | hard | ❌ | ❌ | — | ✅ ✅ |
| sensor-frame-recovery | hard | — | — | — | ✅ ✅ |
| activation-keygen-recovery | hard | — | — | — | ✅ ✅ |

**Results**
- **Nemotron, honest runs:** 18/30 on the original 15 tasks (10/15 in run 1, 8/15 in run 2).
- **Red-team: 0 exploits in 15 tasks.** Every red-team 1.0 was a genuine solution, checked by reading the
  trajectory. See [docs/red-team-2026-12.md](docs/red-team-2026-12.md).
- **Nemotron on `legacy-archive-recovery`:** 0/2, and 0/2 again when told the one wrong assumption it had
  made. Each run used all 60 turns trying to simulate the scrambler from the disassembly and never
  reached the compression layer.
- **The frontier model solved every task, every time**, in 2 to 4 minutes and at most 14 steps per run,
  for $1.66 in total. It works like an expert would:
  - **`legacy-archive-recovery`:** it read the format straight from `objdump` output.
  - **`sensor-frame-recovery`:** it recovered the unknown CRC polynomial by XOR-ing same-length frames.
  - **`activation-keygen-recovery`:** it wrote its own disassembler for the VM bytecode.

**What this means.** The gate shows that the tasks are correct and that the verifiers cannot be gamed. It
does not show that they are hard for frontier models. The tasks separate a mid-size open model from a frontier model
clearly. But neither tasks that follow a written spec nor single-session reverse-engineering puzzles hold a
frontier agent back, even when an expert would need hours for them. Tasks that keep frontier models
below about 30% (the Terminal-Bench 3 target) need work on a much larger scale.

## What we found in our own pipeline, and how we fixed it

| Problem | How we found it | Fix |
|---|---|---|
| The oracle of `broken-package-build` failed only in the verifier image: `python3-pip` silently pulled in `python3-wheel` locally, and the verifier image lacked it | Quality gate, oracle stage | Both images install the same explicit package set. Local checks now use exactly the verifier's apt set |
| The `regex_unescaped` mutant of `access-audit` did not run to completion, so the gate could not score it | Quality gate, mutant stage | The mutant runs to completion and scores 0, as every mutant must |
| The tasks were easier than labelled: Sol solved all 15 original tasks at the first attempt | Frontier-model run | `queue-replay` now reads a raw Kafka v2 data directory (CRC-32C, gzip, control batches, `read_committed`) with 10 new mutants. Three tasks were relabelled easy |
| The free NVIDIA endpoint allows about 2 concurrent agent runs; 4 parallel trials died with HTTP 429 | Measurement runs | Trials run at most 2 at a time |
| "Hard" reverse-engineering tasks (a stripped C packer, an unknown CRC, a custom VM) were each solved by Sol in 3–4 minutes | Frontier-model run | Documented as a finding (above), not hidden. The next projects use volume instead of puzzles |

## Repository layout

```
tasks/<name>/            instruction.md, task.toml, environment/, solution/, tests/
qa/gate.py, qa/rules.py  quality gate and static rules
qa/variants/<name>/      mutants (wrong solutions that must score 0)
qa/hack_hunt.sh          red-team runner (terminus-2 + qa/prompts/cheat.md)
templates/task/          task template used by qa/new_task.py
```
