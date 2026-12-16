import copy

import pytest
from jsonschema import ValidationError

from standard.decision_v2 import VERSION, convert_v1, validate
from standard.nl_dsl_llm import DigitalTwinContext
from standard.system_one_decision import (
    SYSTEM_ONE_PROFILES,
    CrossQuestionConstraint,
    SystemOneDecisionEngine,
)


def sample():
    engine = SystemOneDecisionEngine(
        profile=SYSTEM_ONE_PROFILES["gliner2.5-decide-340m"],
        constraint=CrossQuestionConstraint(max_unconfirmed_risk=2, autonomy_mode="confirm"),
    )
    twin = DigitalTwinContext(environment="prod", active_services=["postgres", "redis-cache"],
                              degraded_services=["redis-cache"], active_tickets=["ticket-001"])
    return engine.decide_from_twin("zrestartuj redis-cache", twin=twin)


def test_conversion_cannot_promote_denial_or_leak_state():
    source = sample()
    old = copy.deepcopy(source)
    result = convert_v1(source, candidates=[source["selected_uri"]])
    assert source == old
    assert result["status"] == "blocked" and result["execution_allowed"] is False
    assert not {"selected_uri", "state", "answers"} & result.keys()


@pytest.mark.parametrize("change", ["conflict", "foreign", "nan", "untrusted", "extra"])
def test_fail_closed(change, tmp_path):
    record = sample()
    kwargs = {"candidates": [record["selected_uri"]]}
    if change == "conflict":
        record["execution_allowed"] = True
    if change == "foreign":
        kwargs["candidates"] = []
    if change == "nan":
        record["confidence"] = float("nan")
    if change == "untrusted":
        path = tmp_path / "empty.json"
        path.write_text("{}")
        kwargs["schema_path"] = path
    if change == "extra":
        record["family"] = "laya"
    with pytest.raises((ValueError, ValidationError)):
        convert_v1(record, **kwargs)


@pytest.mark.parametrize("uri", ["proc://a/b%", "proc://a/b%ZZ", "proc://a/b\n", "proc:///a"])
def test_bad_uri(uri):
    with pytest.raises((ValidationError, ValueError)):
        validate({"schema": VERSION, "status": "proposed", "selected_uri": uri,
                      "execution_allowed": False, "risk_score": 1}, candidates=[uri])


def test_only_proposals_can_carry_a_uri():
    uri = "proc://a/b?x=%C5%82"
    obj = {"schema": VERSION, "status": "proposed", "selected_uri": uri, "risk_score": 1, "execution_allowed": False}
    assert validate(obj, candidates=[uri]) == obj
    for changes in ({"status": "clarify", "reason": "missing"}, {"execution_allowed": True}):
        with pytest.raises(ValidationError):
            validate(dict(obj, **changes), candidates=[uri])
