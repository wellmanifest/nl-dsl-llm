"""Conformance of the URI query grammar used by the System One schema."""

import json
import re
from pathlib import Path

import pytest


@pytest.mark.parametrize("value", ["%2f", "a%20b", "%C5%82", "%25&other=text"])
def test_query_octets(value):
    path = Path(__file__).parents[1] / "schemas" / "system-one-decision.schema.json"
    pattern = json.loads(path.read_text(encoding="utf-8"))["$defs"]["actionUri"]["pattern"]
    prefix = "proc://ui/inspect?name="
    assert re.fullmatch(pattern, prefix + value)
    for invalid in ("%", "%0", "%GG", "%fX", "%%20", "%2&x=3"):
        assert not re.fullmatch(pattern, prefix + value + invalid)
