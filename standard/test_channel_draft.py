"""Tests for unified text/audio draft JSON extraction and reconciliation (ND-01)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from standard.channel_draft import extract_channel_draft, reconcile_channel_drafts

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/channel-draft.schema.json").read_text(encoding="utf-8"))


def _validate_if_jsonschema(doc: dict) -> None:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return
    Draft202012Validator.check_schema(SCHEMA)
    Draft202012Validator(SCHEMA).validate(doc)


def test_matching_meaning_across_text_and_audio_produces_consistent_draft() -> None:
    text_draft = extract_channel_draft(
        "text", "pokaż otwarte tickety", source_ref="msg://chat/1"
    )
    audio_draft = extract_channel_draft(
        "audio", "show open tickets", source_ref="audio://voice/1"
    )
    before_text = copy.deepcopy(text_draft)
    before_audio = copy.deepcopy(audio_draft)

    result = reconcile_channel_drafts(audio_draft, text_draft)

    assert text_draft == before_text
    assert audio_draft == before_audio
    assert result["status"] == "draft"
    assert result["human_review_required"] is False
    assert result["conflicts"] == []
    assert result["channels"] == ["audio", "text"]
    assert result["fields"]["action"] == "list"
    assert result["fields"]["entity"] == "ticket"
    assert result["fields"]["status"] == "OPEN"
    assert result["fields"]["polarity"] == "affirmed"
    assert result["replaces_source_evidence"] is False
    assert result["authority"] == "none"
    assert len(result["source_evidence"]) == 2
    assert {e["source_ref"] for e in result["source_evidence"]} == {
        "msg://chat/1",
        "audio://voice/1",
    }
    _validate_if_jsonschema(text_draft)
    _validate_if_jsonschema(audio_draft)
    _validate_if_jsonschema(result)


@pytest.mark.parametrize(
    ("text_input", "audio_input", "expected_field"),
    [
        ("zamknij ticket 12", "zamknij ticket 19", "id"),
        ("pokaż otwarte tickety", "pokaż zamknięte tickety", "status"),
        ("zamknij ticket 12", "nie zamykaj ticket 12", "polarity"),
        ("zamknij ticket 12", "usuń ticket 12", "action"),
    ],
)
def test_contradictory_values_require_human_and_preserve_source_evidence(
    text_input: str, audio_input: str, expected_field: str
) -> None:
    text_draft = extract_channel_draft("text", text_input, source_ref="msg://chat/2")
    audio_draft = extract_channel_draft("audio", audio_input, source_ref="audio://voice/2")

    result = reconcile_channel_drafts(text_draft, audio_draft)
    reversed_result = reconcile_channel_drafts(audio_draft, text_draft)

    assert result == reversed_result
    assert result["status"] == "review_required"
    assert result["human_review_required"] is True
    assert result["replaces_source_evidence"] is False
    assert result["authority"] == "none"
    assert result["fields"][expected_field] is None
    conflict_fields = {entry["field"] for entry in result["conflicts"]}
    assert expected_field in conflict_fields
    for entry in result["conflicts"]:
        assert entry["resolution"] == "human_review_required"
        assert set(entry["evidence_refs"]) == {"audio", "text"}
    assert [e["raw_text"] for e in result["source_evidence"]] == [audio_input, text_input]
    _validate_if_jsonschema(result)


def test_invalid_channels_same_channel_and_tampered_evidence_rejected() -> None:
    with pytest.raises(ValueError):
        extract_channel_draft("video", "show tickets", source_ref="vid://1")
    with pytest.raises(ValueError):
        extract_channel_draft("text", "   ", source_ref="msg://1")
    with pytest.raises(ValueError):
        extract_channel_draft("text", "ok\x00bad", source_ref="msg://1")

    d1 = extract_channel_draft("text", "show open tickets", source_ref="msg://1")
    d2 = extract_channel_draft("text", "show open tickets", source_ref="msg://2")
    with pytest.raises(ValueError):
        reconcile_channel_drafts(d1, d2)

    tampered = extract_channel_draft("audio", "show open tickets", source_ref="audio://1")
    tampered["source_evidence"]["raw_text"] = "show closed tickets"
    with pytest.raises(ValueError):
        reconcile_channel_drafts(d1, tampered)
