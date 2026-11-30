"""Tests for the auth TokenRecord persistence mapping."""

import dataclasses
import json

import pytest

from brave_auth.brave_auth_record import TokenRecord


def test_round_trip_preserves_all_fields():
    record = TokenRecord(
        access_token="abc", expires_at=123.5, refresh_token="r1", scope="a b", obtained_at=7.0
    )
    clone = TokenRecord.from_json(json.loads(json.dumps(record.as_json())))
    assert clone == record


def test_defaults_and_null_refresh_round_trip():
    record = TokenRecord(access_token="abc")
    clone = TokenRecord.from_json(json.loads(json.dumps(record.as_json())))
    assert clone == record and clone.refresh_token is None and clone.expires_at == 0.0


def test_from_json_rejects_malformed_payloads():
    with pytest.raises(ValueError):
        TokenRecord.from_json(["abc"])
    with pytest.raises(ValueError, match="access_token"):
        TokenRecord.from_json({"access_token": ""})
    with pytest.raises(ValueError, match="refresh_token"):
        TokenRecord.from_json({"access_token": "a", "refresh_token": 5})
    with pytest.raises(ValueError, match="malformed"):
        TokenRecord.from_json({"access_token": "a", "expires_at": "soon"})


def test_record_is_frozen():
    record = TokenRecord(access_token="abc")
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.access_token = "x"  # type: ignore[misc]
