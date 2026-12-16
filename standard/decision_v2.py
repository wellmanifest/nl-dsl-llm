"""Lossy, non-authorizing projection of either historical decision dialect."""
import hashlib
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
VERSION = "wellmanifest.system-one-decision/v2"
VALIDATOR = Draft202012Validator(json.loads(
    (SCHEMAS / "system-one-decision-v2.schema.json").read_text(encoding="utf-8")
))
# Identifiers alone cannot distinguish the two closed v1 records. Only load
# reviewed legacy schemas, never resolve schema URLs from an incoming record.
LEGACY = {
    "55527c3684857e9523ca7eeb1fc3bf950684dd1cf7915fae410b3222194d8175": "dsl",
    "a738e542ccb76ecb24f656f57ff8c7011eecb27e817876d44b06d262673f7f97": "dsl",
    "db2f3d38d186f97dde3b09bf10a95b5815ba43e6c23adf15291ebae6e719a53a": "uri",
    "5edc4248b9e3c681726626e871a2342fa5e5887f2764f9e87c9aea20485395cb": "uri",
}


def validate(decision, *, candidates):
    """Check the wire format and exact membership of a proposed catalog URI."""
    json.dumps(decision, allow_nan=False)
    VALIDATOR.validate(decision)
    if decision["status"] == "proposed":
        uri = decision["selected_uri"]
        if not isinstance(candidates, (list, tuple, set, frozenset)) or uri not in candidates:
            raise ValueError("URI outside the approved catalog")
        if any(c.isspace() for c in uri):
            raise ValueError("Invalid whitespace in URI")
    return decision


def convert_v1(record, *, candidates, schema_path=SCHEMAS / "system-one-decision.schema.json"):
    """Read an explicitly selected source profile, discard raw state and grants."""
    raw = Path(schema_path).read_bytes()
    dialect = LEGACY.get(hashlib.sha256(raw).hexdigest())
    if not dialect:
        raise ValueError("Unrecognized legacy schema")
    json.dumps(record, allow_nan=False)
    Draft202012Validator(json.loads(raw), format_checker=FormatChecker()).validate(record)
    uri, risk, vote = (record[k] for k in ("selected_uri", "risk_score", "execution_allowed"))
    answers = record["answers"]
    dsl = dialect == "dsl"
    expected_vote = ("yes" if vote else "no") if dsl else vote
    if (answers["uri_choice"] != uri or answers["execution_allowed"] != expected_vote
            or answers["risk_score"] != (str(risk) if dsl else risk)
            or (record.get("blocked_by_constraint") and vote)):
        raise ValueError("Inconsistent legacy answers")
    for question in record["questions"]:
        key = question["name" if dsl else "id"]
        scores = record["probabilities"][key]
        if set(scores) != set(question["options"]) or not math.isclose(
                sum(scores.values()), 1.0, abs_tol=1e-6):
            raise ValueError("Invalid probability distribution")
    if uri not in record["questions"][0]["options"]:
        raise ValueError("Choice outside offered options")
    out = {"schema": VERSION, "status": "proposed", "execution_allowed": False,
               "model_id": record["model_id" if dsl else "model_profile_id"],
               "model_family": record["model_family" if dsl else "family"],
               "confidence": record["confidence"], "risk_score": risk, "selected_uri": uri}
    validate(out, candidates=candidates)
    if not vote:
        del out["selected_uri"]
        out.update(status="blocked", reason="legacy_denial")
    return validate(out, candidates=candidates)
