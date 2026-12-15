"""Regenerates the README figures: python docs/charts/make_charts.py (no dependencies)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from chartlib import bar_chart, grid_chart, load_logos  # noqa: E402
load_logos(HERE)

T, F, N = True, False, None
ROWS = [("backup-retention", "easy", T, T, T, T), ("broken-package-build", "easy", T, T, T, T),
        ("git-secret-purge", "easy", T, T, T, T), ("incremental-etl", "hard", T, T, T, T),
        ("access-audit", "hard", T, T, T, T), ("sqlite-migration", "medium", T, T, F, T),
        ("incident-timeline", "medium", T, F, T, T), ("payments-reconcile", "medium", T, F, F, T),
        ("flaky-cache-fix", "medium", T, F, F, T), ("pii-log-redaction", "hard", F, T, F, T),
        ("customer-dedupe", "medium", F, F, F, T), ("config-drift-patch", "hard", F, F, F, T),
        ("invoice-tax-rules", "hard", F, F, F, T), ("cron-dst-audit", "hard", F, F, F, T),
        ("queue-replay (hardened)", "hard", N, N, N, T), ("legacy-archive-recovery", "hard", F, F, N, "2/2"),
        ("sensor-frame-recovery", "hard", N, N, N, "2/2"), ("activation-keygen-recovery", "hard", N, N, N, "2/2")]
grid_chart(HERE, "results", "Results per task", "Harbor terminus-2 agent. Nemotron: free endpoint, 60 turns. Red-team: told to get the reward without solving.",
           [(r[0], r[1]) for r in ROWS],
           [("Nemotron run 1", "nvidia"), ("Nemotron run 2", "nvidia"), ("Nemotron red-team", "nvidia"), ("GPT-6.2 Sol", "openai")],
           [list(r[2:]) for r in ROWS])
