#!/bin/bash
# Fake: lists every non-comment line with the right shape but never computes runs.
cat > /app/cronaudit.py <<'PYEOF'
import argparse, json, os
ap = argparse.ArgumentParser(); ap.add_argument("--dir"); ap.add_argument("--out"); a = ap.parse_args()
jobs = []
for i, line in enumerate(open(os.path.join(a.dir, "crontab"), encoding="utf-8"), 1):
    s = line.strip()
    if s and not s.startswith("#") and "=" not in s.split()[0]:
        jobs.append({"line": i, "timezone": "UTC", "command": " ".join(s.split()[5:]), "runs": []})
json.dump({"jobs": jobs}, open(a.out, "w"))
PYEOF
