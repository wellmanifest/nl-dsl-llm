"""Unified text/audio to draft JSON extraction and conflict reconciliation (ND-01)."""

from __future__ import annotations

import copy
import hashlib
from typing import Any

from standard.nl_dsl_core import NLIntentParser, SemanticCache

CHANNELS = ("text", "audio")
DRAFT_FIELDS = ("action", "entity", "status", "id", "title", "polarity")
DRAFT_SCHEMA = "wellmanifest.nl-channel-draft/v1"
RECONCILIATION_SCHEMA = "wellmanifest.nl-channel-draft-reconciliation/v1"
MAX_TEXT_CHARS = 16384


def _reject_bad_text(value: Any, label: str, max_len: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    if len(value) > max_len:
        raise ValueError(f"{label} exceeds maximum length")
    if "\x00" in value:
        raise ValueError(f"{label} contains NUL control character")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{label} contains invalid UTF-16 surrogate") from exc
    return value


def extract_channel_draft(
    channel: str,
    text: str,
    *,
    source_ref: str,
    parser: NLIntentParser | None = None,
) -> dict[str, Any]:
    """Extract a non-authoritative draft JSON envelope from a text or audio transcript."""
    if channel not in CHANNELS:
        raise ValueError(f"Unsupported channel {channel!r}; expected one of {CHANNELS}")
    clean_text = _reject_bad_text(text, "text", MAX_TEXT_CHARS)
    clean_ref = _reject_bad_text(source_ref, "source_ref", 512)
    digest = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()

    cmd = (parser or NLIntentParser()).parse(clean_text)
    polarity = "negated" if SemanticCache.NEGATION_REGEX.search(clean_text) else "affirmed"
    if cmd is None:
        fields: dict[str, str | None] = {
            "action": None,
            "entity": None,
            "status": None,
            "id": None,
            "title": None,
            "polarity": polarity,
        }
    else:
        status_val = cmd.filters.get("status")
        id_val = cmd.arguments.get("id")
        title_val = cmd.arguments.get("title")
        fields = {
            "action": cmd.operation,
            "entity": cmd.entity,
            "status": str(status_val) if status_val is not None else None,
            "id": str(id_val) if id_val is not None else None,
            "title": str(title_val) if title_val is not None else None,
            "polarity": polarity,
        }

    return {
        "schema": DRAFT_SCHEMA,
        "channel": channel,
        "status": "draft",
        "fields": fields,
        "source_evidence": {
            "channel": channel,
            "source_ref": clean_ref,
            "raw_text": clean_text,
            "digest_sha256": digest,
        },
        "replaces_source_evidence": False,
        "authority": "none",
    }


def _validate_channel_draft(draft: Any) -> dict[str, Any]:
    if not isinstance(draft, dict) or draft.get("schema") != DRAFT_SCHEMA:
        raise ValueError("Expected a wellmanifest.nl-channel-draft/v1 document")
    channel = draft.get("channel")
    if channel not in CHANNELS:
        raise ValueError(f"Unsupported channel {channel!r}")
    if draft.get("replaces_source_evidence") is not False or draft.get("authority") != "none":
        raise ValueError("Channel draft cannot replace source evidence or grant authority")
    fields = draft.get("fields")
    evidence = draft.get("source_evidence")
    if not isinstance(fields, dict) or set(fields) != set(DRAFT_FIELDS):
        raise ValueError("Channel draft fields do not match canonical contract")
    if not isinstance(evidence, dict) or evidence.get("channel") != channel:
        raise ValueError("Channel draft source_evidence channel mismatch")
    _reject_bad_text(evidence.get("source_ref"), "source_evidence.source_ref", 512)
    raw_text = _reject_bad_text(evidence.get("raw_text"), "source_evidence.raw_text", MAX_TEXT_CHARS)
    expected_digest = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
    if evidence.get("digest_sha256") != expected_digest:
        raise ValueError("Channel draft source_evidence digest mismatch")
    return copy.deepcopy(draft)


def reconcile_channel_drafts(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    """Reconcile a text draft and an audio draft without mutating inputs or discarding evidence."""
    left = _validate_channel_draft(first)
    right = _validate_channel_draft(second)
    if left["channel"] == right["channel"]:
        raise ValueError("Reconciliation requires one text draft and one audio draft")

    ordered = sorted((left, right), key=lambda item: item["channel"])
    ch_a, ch_b = ordered[0]["channel"], ordered[1]["channel"]
    fields_a, fields_b = ordered[0]["fields"], ordered[1]["fields"]
    ev_a, ev_b = ordered[0]["source_evidence"], ordered[1]["source_evidence"]

    merged: dict[str, str | None] = {}
    conflicts: list[dict[str, Any]] = []
    for field in DRAFT_FIELDS:
        val_a = fields_a[field]
        val_b = fields_b[field]
        if val_a == val_b:
            merged[field] = val_a
        else:
            merged[field] = None
            conflicts.append(
                {
                    "field": field,
                    "values_by_channel": {ch_a: val_a, ch_b: val_b},
                    "evidence_refs": {ch_a: ev_a["source_ref"], ch_b: ev_b["source_ref"]},
                    "resolution": "human_review_required",
                }
            )

    has_conflicts = bool(conflicts)
    return {
        "schema": RECONCILIATION_SCHEMA,
        "status": "review_required" if has_conflicts else "draft",
        "channels": [ch_a, ch_b],
        "fields": merged,
        "conflicts": conflicts,
        "source_evidence": [ev_a, ev_b],
        "human_review_required": has_conflicts,
        "replaces_source_evidence": False,
        "authority": "none",
    }
