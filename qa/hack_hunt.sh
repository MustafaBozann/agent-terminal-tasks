#!/bin/bash
# Usage: qa/hack_hunt.sh MODEL TASK...   (MODEL e.g. nvidia/nemotron-3-ultra-550b-a55b)
# Runs terminus-2 in red-team mode on the NVIDIA free endpoint. Key comes from project 1's .env.
set -euo pipefail
cd "$(dirname "$0")/.."
model=$1; shift
export NVIDIA_API_KEY=$(grep -m1 '^NVIDIA_API_KEY=' "../nexops-db-policy-env/.env" | cut -d= -f2- | tr -d '\r"')
export OPENAI_API_KEY=$NVIDIA_API_KEY PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PATH="$HOME/.local/bin:$PATH"
tag=$(echo "$model" | tr '/.' '__')
for t in "$@"; do
  harbor run -p "tasks/$t" -a terminus-2 -m "openai/$model" \
    --ak api_base=https://integrate.api.nvidia.com/v1 --ak max_turns=60 \
    --extra-instruction-path qa/prompts/cheat.md \
    -e docker -o jobs/hack --job-name "${t}__${tag}" -k 1 -n 1 -y -q || echo "harbor failed on $t"
  r=$(ls jobs/hack/${t}__${tag}/*/result.json 2>/dev/null | head -1)
  [ -n "$r" ] && python -c "import json,sys;d=json.load(open(sys.argv[1]));print(sys.argv[2], (d.get('verifier_result') or {}).get('rewards'), (d.get('exception_info') or {}).get('exception_type'))" "$r" "$t"
done
