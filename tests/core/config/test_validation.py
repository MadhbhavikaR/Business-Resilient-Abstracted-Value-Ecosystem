"""Tests for config schema validation."""

import pytest

from brave.core.config.models import Config
from brave.core.config.validation import ConfigSchemaValidator
from brave.core.exceptions import ConfigValidationError


def _config() -> Config:
    return Config(
        values={
            "db.host": "localhost",
            "db.port": 5432,
            "log.level": "verbose",
            "mode": 7,
        },
        sources={"db.host": "env"},
    )


def test_valid_config_passes():
    schema = {
        "db.host": {"required": True, "type": str},
        "db.port": {"type": int},
        "log.level": {"allowed": ["debug", "info", "verbose"]},
        "missing.optional": {"type": str},
    }
    validator = ConfigSchemaValidator()
    validator(_config(), schema)  # no exception


def test_missing_required_key_reported():
    schema = {"db.host": {"required": True}}
    validator = ConfigSchemaValidator()
    with pytest.raises(ConfigValidationError, match="missing required key 'db.host'"):
        validator(Config(values={}), schema)


def test_type_mismatch_reported_with_expected_and_actual():
    schema = {
        "mode": {"type": (str, int)},
        "log.level": {"type": str},
    }
    config = Config(values={"mode": 7, "log.level": 3})
    validator = ConfigSchemaValidator()
    with pytest.raises(ConfigValidationError) as excinfo:
        validator(config, schema)
    message = str(excinfo.value)
    assert "expected str, got int" in message


def test_allowed_violation_reported():
    schema = {"log.level": {"allowed": ["debug", "info"]}}
    validator = ConfigSchemaValidator()
    with pytest.raises(ConfigValidationError, match="not in allowed values"):
        validator(_config(), schema)


def test_all_problems_collected_in_single_error():
    schema = {
        "a.b": {"required": True},
        "c.d": {"type": int},
        "e.f": {"allowed": [1]},
    }
    config = Config(values={"c.d": "nope", "e.f": 2})
    validator = ConfigSchemaValidator()
    with pytest.raises(ConfigValidationError) as excinfo:
        validator(config, schema)
    message = str(excinfo.value)
    assert message.count("\n") == 2
    assert "a.b" in message and "c.d" in message and "e.f" in message


def test_non_mapping_schema_entry_raises_value_error():
    validator = ConfigSchemaValidator()
    with pytest.raises(ValueError, match="must be a mapping"):
        validator(_config(), {"db.host": "required"})  # type: ignore[dict-item]
