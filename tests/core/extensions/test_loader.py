"""Tests for the extension loader."""

import textwrap

import pytest

from brave.core.extensions import ExtensionContract, ExtensionManifest, load_extension
from brave.core.exceptions import ExtensionLoadError


@pytest.fixture()
def ext_module(tmp_path, monkeypatch):
    """Create an importable module 'fake_ext' with class and factory targets."""
    (tmp_path / "fake_ext.py").write_text(
        textwrap.dedent(
            """
        from brave.core.extensions import ExtensionContract

        class FakeExtension(ExtensionContract):
            def __init__(self):
                super().__init__("fake", capabilities=["fake.do"])

        def make_fake():
            return FakeExtension()

        def broken_factory():
            return 42

        not_a_target = 42
        """
        )
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    return "fake_ext"


def _manifest(entry_point: str, name: str = "fake") -> ExtensionManifest:
    return ExtensionManifest(name=name, entry_point=entry_point)


def test_load_class_entry_point(ext_module):
    extension = load_extension(_manifest("fake_ext:FakeExtension"))
    assert isinstance(extension, ExtensionContract)
    assert extension.name == "fake"
    assert extension.capabilities == frozenset({"fake.do"})


def test_load_factory_entry_point(ext_module):
    extension = load_extension(_manifest("fake_ext:make_fake"))
    assert isinstance(extension, ExtensionContract)
    assert extension.name == "fake"


def test_bad_entry_point_format():
    with pytest.raises(ExtensionLoadError, match="module:attribute"):
        load_extension(_manifest("fakesext"))


def test_missing_module_raises(ext_module):
    with pytest.raises(ExtensionLoadError, match="cannot import"):
        load_extension(_manifest("no_such_module:FakeExtension"))


def test_missing_attribute_raises(ext_module):
    with pytest.raises(ExtensionLoadError, match="has no attribute 'Nope'"):
        load_extension(_manifest("fake_ext:Nope"))


def test_non_callable_target_raises(ext_module):
    with pytest.raises(ExtensionLoadError, match="not callable"):
        load_extension(_manifest("fake_ext:not_a_target"))


def test_factory_returning_non_contract_raises(ext_module):
    with pytest.raises(ExtensionLoadError, match="did not produce an ExtensionContract"):
        load_extension(_manifest("fake_ext:broken_factory"))


def test_name_mismatch_raises(ext_module):
    with pytest.raises(ExtensionLoadError, match="name mismatch"):
        load_extension(_manifest("fake_ext:FakeExtension", name="other"))


def test_loader_makes_plugin_directory_importable(tmp_path):
    source_dir = tmp_path / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "plugin_mod.py").write_text(
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "class PluginExtension(ExtensionContract):\n"
        "    def __init__(self):\n"
        '        super().__init__(name="syspath-ext")\n'
    )
    (tmp_path / "extension.yaml").write_text(
        "name: syspath-ext\nentry_point: plugin_mod:PluginExtension\n"
    )
    manifest = ExtensionManifest.from_file(tmp_path / "extension.yaml")
    extension = load_extension(manifest)
    assert extension.name == "syspath-ext"


def test_loader_makes_package_parent_importable(tmp_path):
    source_dir = tmp_path / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    package = source_dir / "loader_pkg_demo"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "tui_ext.py").write_text(
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "class HelloWorldExtension(ExtensionContract):\n"
        "    def __init__(self):\n"
        '        super().__init__(name="hello-world")\n',
        encoding="utf-8",
    )
    (tmp_path / "extension.yaml").write_text(
        "name: hello-world\nentry_point: loader_pkg_demo.tui_ext:HelloWorldExtension\n",
        encoding="utf-8",
    )

    manifest = ExtensionManifest.from_file(tmp_path / "extension.yaml")
    extension = load_extension(manifest)
    assert extension.name == "hello-world"


def test_loader_requires_src_directory_for_manifest_extensions(tmp_path):
    (tmp_path / "legacy_mod.py").write_text(
        "from brave.core.extensions import ExtensionContract\n"
        "class LegacyExtension(ExtensionContract):\n"
        "    def __init__(self):\n"
        "        super().__init__(name='legacy-ext')\n",
        encoding="utf-8",
    )
    (tmp_path / "extension.yaml").write_text(
        "name: legacy-ext\nentry_point: legacy_mod:LegacyExtension\n",
        encoding="utf-8",
    )

    manifest = ExtensionManifest.from_file(tmp_path / "extension.yaml")
    with pytest.raises(ExtensionLoadError, match="missing src/ directory"):
        load_extension(manifest)
