"""Tests for the extension loader."""

import sys
import textwrap

import pytest

from brave.core.extensions import ExtensionContract, ExtensionManifest, load_extension
from brave.core.exceptions import ExtensionLoadError
from brave.core.extensions import tui_sdk_range_check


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


def test_tui_sdk_range_mismatch_raises_before_import(ext_module, monkeypatch):
    class _Dist:
        @staticmethod
        def locate_file(_path):
            return "/fake/site-packages"

    monkeypatch.setattr(tui_sdk_range_check, "version", lambda _name: "0.1.0")
    monkeypatch.setattr(tui_sdk_range_check, "distribution", lambda _name: _Dist())
    manifest = ExtensionManifest(name="fake", entry_point="fake_ext:make_fake", tui_sdk=">=0.2,<0.3")

    with pytest.raises(ExtensionLoadError, match="requires brave-tui-sdk '>=0.2,<0.3' but 0.1.0"):
        load_extension(manifest)


def test_tui_sdk_range_missing_package_raises(ext_module, monkeypatch):
    def not_installed(_name):
        raise tui_sdk_range_check.PackageNotFoundError(_name)

    monkeypatch.setattr(tui_sdk_range_check, "version", not_installed)
    manifest = ExtensionManifest(name="fake", entry_point="fake_ext:make_fake", tui_sdk=">=0.1,<0.2")

    with pytest.raises(ExtensionLoadError, match="brave-tui-sdk is not installed"):
        load_extension(manifest)


def test_tui_sdk_range_match_loads(ext_module, monkeypatch):
    monkeypatch.setattr(tui_sdk_range_check, "version", lambda _name: "0.1.0")
    manifest = ExtensionManifest(name="fake", entry_point="fake_ext:make_fake", tui_sdk=">=0.1,<0.2")

    assert load_extension(manifest).name == "fake"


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
    (tmp_path / "extension.yaml").write_text("name: syspath-ext\nentry_point: plugin_mod:PluginExtension\n")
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


def test_loader_adds_declared_import_paths(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.path", list(sys.path))
    extension_dir = tmp_path / "ext"
    shared_dir = tmp_path / "shared" / "src"
    (extension_dir / "src").mkdir(parents=True)
    shared_dir.mkdir(parents=True)
    (shared_dir / "declared_shared_helper.py").write_text("VALUE = 'shared'\n", encoding="utf-8")
    (extension_dir / "src" / "declared_path_ext.py").write_text(
        "from brave.core.extensions import ExtensionContract\n"
        "from declared_shared_helper import VALUE\n"
        "\n"
        "class DeclaredPathExtension(ExtensionContract):\n"
        "    def __init__(self):\n"
        "        super().__init__(name=VALUE)\n",
        encoding="utf-8",
    )
    (extension_dir / "extension.yaml").write_text(
        "name: shared\n"
        "entry_point: declared_path_ext:DeclaredPathExtension\n"
        "import_paths:\n"
        "  - ../shared/src\n",
        encoding="utf-8",
    )

    manifest = ExtensionManifest.from_file(extension_dir / "extension.yaml")
    extension = load_extension(manifest)
    assert extension.name == "shared"


def test_loader_rejects_missing_import_path(tmp_path):
    (tmp_path / "src").mkdir()
    manifest = ExtensionManifest(
        name="missing-import",
        entry_point="nothing:Nothing",
        import_paths=("does-not-exist",),
        source_path=tmp_path / "extension.yaml",
    )
    with pytest.raises(ExtensionLoadError, match="is not a directory"):
        load_extension(manifest)


def test_loader_rejects_absolute_import_path(tmp_path):
    (tmp_path / "src").mkdir()
    manifest = ExtensionManifest(
        name="absolute-import",
        entry_point="nothing:Nothing",
        import_paths=(str(tmp_path),),
        source_path=tmp_path / "extension.yaml",
    )
    with pytest.raises(ExtensionLoadError, match="must be relative"):
        load_extension(manifest)
