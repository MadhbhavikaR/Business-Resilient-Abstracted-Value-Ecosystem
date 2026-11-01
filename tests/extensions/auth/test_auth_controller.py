"""Tests for auth screen controller module."""

from __future__ import annotations

import importlib.util
from pathlib import Path


def _load_auth_controller_module():
    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_screen"
        / "auth_controller.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_controller_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_controller module spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_AUTH_CONTROLLER_MODULE = _load_auth_controller_module()
AuthViewController = _AUTH_CONTROLLER_MODULE.AuthViewController


class TestAuthViewController:
    """Verify view-controller screen path contracts."""

    def test_bsml_paths_include_device_and_mode_forms(self) -> None:
        controller = AuthViewController()

        paths = controller.bsml_paths()

        assert set(paths) == {"device_code", "mode_forms"}
        assert paths["device_code"].name == "auth.bsml"
        assert paths["mode_forms"].name == "auth_mode_forms.bsml"

    def test_tcss_paths_include_device_and_mode_forms(self) -> None:
        controller = AuthViewController()

        paths = controller.tcss_paths()

        assert set(paths) == {"device_code", "mode_forms"}
        assert paths["device_code"].name == "auth.tcss"
        assert paths["mode_forms"].name == "auth_mode_forms.tcss"

    def test_alias_methods_match_device_contract_paths(self) -> None:
        controller = AuthViewController()

        assert controller.bsml_path() == controller.bsml_paths()["device_code"]
        assert controller.tcss_path() == controller.tcss_paths()["device_code"]
