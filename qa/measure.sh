#!/bin/bash
# Usage: qa/measure.sh MODEL RUN_TAG TASK...   honest-mode difficulty run (no cheat prompt).
# NVIDIA free tier: keep at most 2 agent runs in flight in total.
set -uo pipefail
cd "$(dirname "$0")/.."
model=$1 run=$2; shift 2
export NVIDIA_API_KEY=$(grep -m1 '^NVIDIA_API_KEY=' "../nexops-db-policy-env/.env" | cut -d= -f2- | tr -d '\r"')
export OPENAI_API_KEY=$NVIDIA_API_KEY PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PATH="$HOME/.local/bin:$PATH"
tag=$(echo "$model" | tr '/.' '__')
for t in "$@"; do
  job="${t}__${tag}__${run}"
  harbor run -p "tasks/$t" -a terminus-2 -m "openai/$model" --ak api_base=https://integrate.api.nvidia.com/v1 --ak max_turns=60 \
    -e docker -o jobs/measure --job-name "$job" -k 1 -n 1 -y -q >/dev/null 2>&1
  r=$(ls jobs/measure/$job/*/result.json 2>/dev/null | head -1)
  [ -n "$r" ] && python -c "import json,sys;d=json.load(open(sys.argv[1]));print(sys.argv[2], (d.get('verifier_result') or {}).get('rewards'), (d.get('exception_info') or {}).get('exception_type'), flush=True)" "$r" "$t"
done
