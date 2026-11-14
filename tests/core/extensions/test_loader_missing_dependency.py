"""Tests that a missing third-party module names the install step in the load error."""

import textwrap

import pytest

from brave.core.exceptions import ExtensionLoadError
from brave.core.extensions import ExtensionManifest, load_extension


@pytest.fixture()
def missing_dep_module(tmp_path, monkeypatch):
    """Create a module 'dep_ext' that imports a package which is not installed."""
    package = tmp_path / "dep_ext"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "extension.py").write_text(
        textwrap.dedent(
            """
        import brave_missing_dependency_for_test
        """
        )
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    return "dep_ext.extension:Target"


def test_missing_third_party_module_names_module_and_pyproject(missing_dep_module):
    manifest = ExtensionManifest(name="dep-ext", entry_point=missing_dep_module)

    with pytest.raises(ExtensionLoadError) as info:
        load_extension(manifest)

    message = str(info.value)
    assert "brave_missing_dependency_for_test" in message
    assert "dep-ext" in message
    assert "pyproject.toml" in message
