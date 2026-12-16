#!/usr/bin/env bash
# Check the installed wheel independently of the source tree and PYTHONPATH.
set -eu
python -I - <<'PY'
import json
from importlib.metadata import distribution
from jsonschema import Draft202012Validator

dist = distribution("wellmanifest-nl-dsl-llm")
files = {str(f): f for f in dist.files or []}
required = {"schemas/nl-plan.schema.json", "schemas/system-one-decision.schema.json"}
if "standard/decision_v2.py" in files:
    required.add("schemas/system-one-decision-v2.schema.json")
for path in sorted(required):
    if path not in files:
        raise SystemExit("Missing installed schema " + path)
    Draft202012Validator.check_schema(json.loads(files[path].read_text()))
    print("Validated", path)
if "standard/decision_v2.py" in files:
    from standard.decision_v2 import VERSION, validate
    validate({"schema": VERSION, "status": "blocked", "reason": "denied",
              "execution_allowed": False}, candidates=[])
PY
