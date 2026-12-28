#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validation for operator-attested first-human-response evidence."""
import datetime as dt
import re


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def parse_aware(value):
    if isinstance(value, dt.datetime):
        parsed = value
    else:
        parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp has no timezone")
    return parsed.astimezone(dt.timezone.utc)


def validate_operator_first_response(response, created_at, now=None):
    """Return UTC responded_at only when the complete operator evidence contract is valid."""
    if not isinstance(response, dict):
        raise ValueError("first_response must be an object")
    if response.get("evidence_type") != "operator_attested_reference":
        raise ValueError("unsupported first-response evidence type")
    if not isinstance(response.get("by"), str) or not response["by"].strip():
        raise ValueError("first-response operator is missing")
    if not isinstance(response.get("channel"), str) or not response["channel"].strip():
        raise ValueError("first-response channel is missing")
    evidence_hash = response.get("evidence_ref_sha256")
    if not isinstance(evidence_hash, str) or not _SHA256_RE.fullmatch(evidence_hash):
        raise ValueError("first-response evidence reference hash is invalid")

    created = parse_aware(created_at)
    responded = parse_aware(response.get("responded_at"))
    recorded = parse_aware(response.get("recorded_at"))
    now_utc = parse_aware(now or dt.datetime.now(dt.timezone.utc))

    if responded < created:
        raise ValueError("response precedes submission")
    if responded > now_utc:
        raise ValueError("response timestamp is in the future")
    if recorded < responded:
        raise ValueError("evidence recorded before response")
    if recorded > now_utc:
        raise ValueError("evidence recording timestamp is in the future")
    return responded
