"""Check packaging inputs before any optional test dependency is installed."""
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_wheel_keeps_validator_resources():
    manifest = tomllib.loads((ROOT / "pyproject.toml").read_text())
    extras = manifest["project"]["optional-dependencies"]
    for group in ("test", "decision"):
        assert "jsonschema>=4.18,<5" in extras[group]
    wheel = manifest["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["force-include"]["schemas"] == "schemas"
    assert "standard" in wheel["packages"]
    resources = {"nl-plan.schema.json", "system-one-decision.schema.json"}
    if (ROOT / "standard/decision_v2.py").exists():
        resources.add("system-one-decision-v2.schema.json")
    for filename in resources:
        schema = json.loads((ROOT / "schemas" / filename).read_text(encoding="utf-8"))
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        expected = "nl-plan/v1" if filename == "nl-plan.schema.json" else "schemas/nl-dsl-llm/" + filename
        assert schema["$id"] == "https://wellmanifest.org/" + expected
