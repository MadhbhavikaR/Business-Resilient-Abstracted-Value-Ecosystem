"""Tests for the mandatory settings_schema checks in config.yaml."""

from __future__ import annotations

from brave_core_sdk.extension_cli.settings_schema_checker import SettingsSchemaChecker

_VALID: dict = {
    "timeout": 10,
    "providers": {"main": {"flow": "device_code"}},
    "settings_schema": {
        "descriptions": {
            "exact": {"timeout": "Timeout in seconds."},
            "regex": {r"^providers\.[^.]+\.flow$": "Auth flow for a provider."},
        }
    },
}


def _check(document: object) -> list[tuple[str, str, str]]:
    diagnostics = SettingsSchemaChecker().check(document, "config.yaml")
    return [(item.severity, item.field, item.message) for item in diagnostics]


def test_complete_block_is_valid() -> None:
    assert _check(_VALID) == []


def test_empty_maps_are_valid_when_there_are_no_defaults() -> None:
    document = {"settings_schema": {"descriptions": {"exact": {}, "regex": {}}}}

    assert _check(document) == []


def test_empty_file_reports_missing_block() -> None:
    assert _check(None) == [
        ("error", "settings_schema", "required settings_schema block is missing"),
    ]


def test_non_mapping_document_is_left_to_config_schema_check() -> None:
    assert _check(["a", "b"]) == []


def test_missing_block_is_an_error_with_fix() -> None:
    diagnostics = SettingsSchemaChecker().check({"timeout": 10}, "config.yaml")

    assert len(diagnostics) == 1
    assert diagnostics[0].severity == "error"
    assert diagnostics[0].file == "config.yaml"
    assert "regex: {}" in diagnostics[0].fix


def test_missing_regex_map_is_an_error() -> None:
    document = {"timeout": 10, "settings_schema": {"descriptions": {"exact": {"timeout": "T."}}}}

    assert _check(document) == [
        ("error", "settings_schema.descriptions.regex", "regex map is required"),
    ]


def test_missing_exact_map_is_an_error() -> None:
    document = {"timeout": 10, "settings_schema": {"descriptions": {"regex": {}}}}

    assert _check(document) == [
        ("error", "settings_schema.descriptions.exact", "exact map is required"),
    ]


def test_unknown_keys_are_errors() -> None:
    document = {
        "timeout": 10,
        "settings_schema": {
            "descriptions": {"exact": {"timeout": "T."}, "regex": {}},
            "extra": 1,
        },
    }
    document["settings_schema"]["descriptions"]["typo"] = {}

    assert _check(document) == [
        ("error", "settings_schema.extra", "unknown key 'extra'"),
        ("error", "settings_schema.descriptions.typo", "unknown key 'typo'"),
    ]


def test_empty_description_text_is_an_error() -> None:
    document = {
        "timeout": 10,
        "settings_schema": {"descriptions": {"exact": {"timeout": "   "}, "regex": {}}},
    }

    assert _check(document) == [
        (
            "error",
            "settings_schema.descriptions.exact.timeout",
            "description must be a non-empty string",
        ),
    ]


def test_uncovered_default_is_an_error_naming_the_key() -> None:
    document = {
        "timeout": 10,
        "retries": 3,
        "settings_schema": {"descriptions": {"exact": {"timeout": "T."}, "regex": {}}},
    }

    assert _check(document) == [
        ("error", "retries", "default has no description in settings_schema"),
    ]


def test_stale_exact_key_is_an_error() -> None:
    document = {
        "timeout": 10,
        "settings_schema": {
            "descriptions": {
                "exact": {"timeout": "T.", "old_name": "Removed setting."},
                "regex": {},
            }
        },
    }

    assert _check(document) == [
        (
            "error",
            "settings_schema.descriptions.exact.old_name",
            "exact description matches no default in config.yaml",
        ),
    ]


def test_invalid_regex_is_an_error() -> None:
    document = {
        "timeout": 10,
        "settings_schema": {"descriptions": {"exact": {"timeout": "T."}, "regex": {"[unclosed": "Broken."}}},
    }

    result = _check(document)

    assert result[0][0] == "error"
    assert result[0][1] == "settings_schema.descriptions.regex.[unclosed"
    assert result[0][2].startswith("regex does not compile")


def test_unused_regex_is_a_warning_not_an_error() -> None:
    document = {
        "timeout": 10,
        "settings_schema": {
            "descriptions": {
                "exact": {"timeout": "T."},
                "regex": {r"^optional\.[^.]+$": "Optional family."},
            }
        },
    }

    assert _check(document) == [
        (
            "warning",
            "settings_schema.descriptions.regex.^optional\\.[^.]+$",
            "regex matches no default in config.yaml",
        ),
    ]


def test_nested_defaults_are_matched_by_regex_only_with_full_match() -> None:
    document = {
        "providers": {"main": {"flow": "x"}},
        "settings_schema": {"descriptions": {"exact": {}, "regex": {r"^providers\.flow$": "Partial."}}},
    }

    assert _check(document) == [
        (
            "error",
            "providers.main.flow",
            "default has no description in settings_schema",
        ),
        (
            "warning",
            "settings_schema.descriptions.regex.^providers\\.flow$",
            "regex matches no default in config.yaml",
        ),
    ]


def test_output_order_is_deterministic() -> None:
    document = {
        "zeta": 1,
        "alpha": 2,
        "settings_schema": {"descriptions": {"exact": {}, "regex": {}}},
    }

    first = _check(document)
    second = _check(document)

    assert first == second
    assert [field for _, field, _ in first] == ["alpha", "zeta"]
