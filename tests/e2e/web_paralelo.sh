#!/usr/bin/env bash
# N9.70: la prueba del navegador en tres procesos a la vez (A, B, C) y un solo resultado (data/validacion_web.json).
# Uso: tests/e2e/web_paralelo.sh site     Sale con error si falla cualquier trozo.
set -u
cd "$(dirname "$0")/../.."
pids=(); for p in A B C; do WEB_PARTE=$p node tests/e2e/web.mjs "${1:-site}" > "/tmp/web_$p.log" 2>&1 & pids+=($!); done
rc=0; for i in 0 1 2; do wait "${pids[$i]}" || rc=1; done
for p in A B C; do echo "=== parte $p ==="; cat "/tmp/web_$p.log"; done
python3 - <<'P'
import json
r = {}
for p in "ABC":
    for k, v in json.load(open(f"data/validacion_web.{p}.json")).items():
        r[k] = r.get(k, True) and v
json.dump(r, open("data/validacion_web.json", "w"), indent=1)
P
exit $rc
