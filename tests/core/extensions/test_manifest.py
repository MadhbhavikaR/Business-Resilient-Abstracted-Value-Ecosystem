"""Tests for the extension manifest model and file loading."""

import json

import pytest

from brave.core.extensions import ExtensionManifest
from brave.core.exceptions import InvalidManifestError


def test_from_dict_defaults():
    manifest = ExtensionManifest.from_dict({"name": "catalog"})
    assert manifest.name == "catalog"
    assert manifest.description == ""
    assert manifest.version == "0.1.0"
    assert manifest.entry_point == ""
    assert manifest.tui_sdk == ""
    assert manifest.dependencies == ()
    assert manifest.dependency_specs == ()
    assert manifest.capabilities == ()
    assert manifest.required_capabilities == ()
    assert manifest.input_types == ()
    assert manifest.output_types == ()
    assert manifest.constraints == {}
    assert manifest.import_paths == ()


def test_tui_sdk_range_is_parsed_and_serialized():
    manifest = ExtensionManifest.from_dict({"name": "catalog", "tui_sdk": ">=0.1,<0.2"})
    assert manifest.tui_sdk == ">=0.1,<0.2"
    assert manifest.to_dict()["tui_sdk"] == ">=0.1,<0.2"


def test_tui_sdk_rejects_invalid_range():
    with pytest.raises(InvalidManifestError, match="tui_sdk"):
        ExtensionManifest.from_dict({"name": "catalog", "tui_sdk": "not a range"})


def test_import_paths_rejects_non_string_entries():
    with pytest.raises(InvalidManifestError, match="import_paths"):
        ExtensionManifest.from_dict({"name": "catalog", "import_paths": [42]})


def test_from_dict_full_round_trip():
    data = {
        "name": "lineage",
        "description": "Lineage graph generation extension",
        "version": "1.2.0",
        "entry_point": "brave_ext_lineage.extension:LineageExtension",
        "dependencies": [
            {
                "name": "catalog",
                "version": "1.0.0",
                "source": "pypi:brave-catalog-extension",
            }
        ],
        "capabilities": ["lineage.build"],
        "required_capabilities": ["catalog.search"],
        "input_types": ["raw.data"],
        "output_types": ["lineage.graph"],
        "constraints": {"max_parallel": 1},
        "import_paths": ["../shared/src"],
    }
    manifest = ExtensionManifest.from_dict(data)
    assert manifest.dependencies == ("catalog",)
    assert manifest.dependency_specs[0].version == "1.0.0"
    assert manifest.import_paths == ("../shared/src",)
    assert manifest.to_dict() == data


def test_from_dict_normalizes_string_list_whitespace():
    manifest = ExtensionManifest.from_dict(
        {
            "name": "lineage",
            "capabilities": ["  lineage.build  "],
            "required_capabilities": ["  catalog.search  "],
            "input_types": ["  raw.data  "],
            "output_types": ["  lineage.graph  "],
        }
    )
    assert manifest.capabilities == ("lineage.build",)
    assert manifest.required_capabilities == ("catalog.search",)
    assert manifest.input_types == ("raw.data",)
    assert manifest.output_types == ("lineage.graph",)


def test_from_dict_dependency_string_short_form():
    manifest = ExtensionManifest.from_dict(
        {
            "name": "lineage",
            "dependencies": ["catalog==1.0.0"],
        }
    )
    assert manifest.dependencies == ("catalog",)
    assert manifest.dependency_specs[0].version == "1.0.0"


def test_from_dict_dependency_requires_exact_version_pin():
    with pytest.raises(InvalidManifestError, match="exact pin format"):
        ExtensionManifest.from_dict({"name": "lineage", "dependencies": ["catalog"]})


@pytest.mark.parametrize("dependency", ["==1.0", "   ==1.0"])
def test_from_dict_dependency_string_requires_name(dependency):
    with pytest.raises(InvalidManifestError, match="must not be empty"):
        ExtensionManifest.from_dict({"name": "lineage", "dependencies": [dependency]})


def test_from_dict_dependency_requires_valid_source_scheme():
    with pytest.raises(InvalidManifestError, match="dependency source"):
        ExtensionManifest.from_dict(
            {
                "name": "lineage",
                "dependencies": [{"name": "catalog", "version": "1.0.0", "source": "svn:repo"}],
            }
        )


def test_from_dict_missing_name():
    with pytest.raises(InvalidManifestError, match="name"):
        ExtensionManifest.from_dict({})


def test_from_dict_non_mapping_document():
    with pytest.raises(InvalidManifestError, match="mapping"):
        ExtensionManifest.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]


def test_from_dict_unknown_field_rejected():
    with pytest.raises(InvalidManifestError, match="unknown manifest fields: bogus"):
        ExtensionManifest.from_dict({"name": "catalog", "bogus": 1})


def test_from_dict_bad_list_field():
    with pytest.raises(InvalidManifestError, match="capabilities"):
        ExtensionManifest.from_dict({"name": "catalog", "capabilities": "not-a-list"})


def test_from_dict_sdk_range_is_optional_and_round_trips():
    assert ExtensionManifest.from_dict({"name": "catalog"}).sdk == ""
    manifest = ExtensionManifest.from_dict({"name": "catalog", "sdk": ">=0.1,<0.2"})
    assert manifest.sdk == ">=0.1,<0.2"
    assert manifest.to_dict()["sdk"] == ">=0.1,<0.2"


def test_from_dict_sdk_must_be_string():
    with pytest.raises(InvalidManifestError, match="'sdk' must be a string"):
        ExtensionManifest.from_dict({"name": "catalog", "sdk": 1})


def test_from_file_yaml(tmp_path):
    path = tmp_path / "extension.yaml"
    path.write_text(
        "name: catalog\n"
        "description: Catalog search provider\n"
        'version: "2.0"\n'
        "dependencies:\n"
        "  - name: search\n"
        '    version: "1.0"\n'
        "    source: local:../search\n"
        "capabilities:\n"
        "  - catalog.search\n"
    )
    manifest = ExtensionManifest.from_file(path)
    assert manifest.name == "catalog"
    assert manifest.description == "Catalog search provider"
    assert manifest.version == "2.0"
    assert manifest.capabilities == ("catalog.search",)
    assert manifest.dependencies == ("search",)


def test_from_file_yml_and_json(tmp_path):
    yml = tmp_path / "extension.yml"
    yml.write_text("name: catalog\n")
    assert ExtensionManifest.from_file(yml).name == "catalog"

    jsn = tmp_path / "extension.json"
    jsn.write_text(json.dumps({"name": "catalog", "entry_point": "pkg.mod:Attr"}))
    manifest = ExtensionManifest.from_file(jsn)
    assert manifest.entry_point == "pkg.mod:Attr"


def test_from_file_unsupported_suffix(tmp_path):
    path = tmp_path / "extension.txt"
    path.write_text("name: catalog")
    with pytest.raises(InvalidManifestError, match="unsupported"):
        ExtensionManifest.from_file(path)


def test_from_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        ExtensionManifest.from_file(tmp_path / "nope.yaml")


def test_from_file_empty_document(tmp_path):
    path = tmp_path / "extension.yaml"
    path.write_text("# only a comment\n")
    with pytest.raises(InvalidManifestError, match="empty"):
        ExtensionManifest.from_file(path)


def test_workflows_resolve_next_to_manifest(tmp_path):
    (tmp_path / "workflows").mkdir()
    (tmp_path / "workflows" / "get-running.yaml").write_text("id: get_running")
    path = tmp_path / "extension.yaml"
    path.write_text("name: dataforge\nworkflows:\n  - workflows/get-running.yaml\n")
    manifest = ExtensionManifest.from_file(path)
    assert manifest.workflows == ("workflows/get-running.yaml",)
    assert manifest.workflow_files() == ((tmp_path / "workflows" / "get-running.yaml").resolve(),)


def test_resource_root_is_manifest_folder_in_source_checkout(tmp_path):
    (tmp_path / "resources").mkdir()
    path = tmp_path / "extension.yaml"
    path.write_text("name: dataforge\n")
    assert ExtensionManifest.from_file(path).resource_root() == tmp_path


def test_resource_root_is_parent_of_meta_package_in_installed_wheel(tmp_path):
    (tmp_path / "resources").mkdir()
    meta_dir = tmp_path / "brave_ext_meta_dataforge"
    meta_dir.mkdir()
    path = meta_dir / "extension.yaml"
    path.write_text("name: dataforge\n")
    assert ExtensionManifest.from_file(path).resource_root() == tmp_path


def test_resource_root_is_none_without_resources_folder(tmp_path):
    path = tmp_path / "extension.yaml"
    path.write_text("name: dataforge\n")
    assert ExtensionManifest.from_file(path).resource_root() is None


@pytest.mark.parametrize(
    "entry",
    ["get-running.yaml", "other/get-running.yaml", "workflows/get-running.json", "../workflows/a.yaml"],
)
def test_workflows_rejects_paths_outside_workflows_folder(entry):
    with pytest.raises(InvalidManifestError, match="must be a file directly under 'workflows/'"):
        ExtensionManifest.from_dict({"name": "dataforge", "workflows": [entry]})


def test_from_file_rejects_missing_workflow_file(tmp_path):
    path = tmp_path / "extension.yaml"
    path.write_text("name: dataforge\nworkflows:\n  - workflows/missing.yaml\n")
    with pytest.raises(InvalidManifestError, match="does not exist"):
        ExtensionManifest.from_file(path)
