"""Deployment assumptions for the offline JSON Schema validators."""
import json
import tomllib
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def test_wheel_keeps_validator_resources():
    manifest = tomllib.loads((ROOT / "pyproject.toml").read_text())
    extras = manifest["project"]["optional-dependencies"]
    for group in ("test", "decision"):
        assert any(dep.startswith("jsonschema>=") for dep in extras[group])
    wheel = manifest["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["force-include"]["schemas"] == "schemas"
    files = list((ROOT / "schemas").glob("system-one-decision*.schema.json"))
    assert files
    for schema in files:
        Draft202012Validator.check_schema(json.loads(schema.read_text()))
