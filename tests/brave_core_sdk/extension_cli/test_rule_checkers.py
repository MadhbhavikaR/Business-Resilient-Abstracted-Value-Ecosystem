"""Tests for the static checkers that enforce the extension authoring rules."""

from __future__ import annotations

import ast
from pathlib import Path

from brave_core_sdk.extension_cli.command_declaration_checker import CommandDeclarationChecker
from brave_core_sdk.extension_cli.entry_name_checker import EntryNameChecker
from brave_core_sdk.extension_cli.handler_print_checker import HandlerPrintChecker
from brave_core_sdk.extension_cli.internal_import_checker import InternalImportChecker
from brave_core_sdk.extension_cli.output_types_checker import OutputTypesChecker
from brave_core_sdk.extension_cli.secret_setting_checker import SecretSettingChecker
from brave_core_sdk.extension_cli.source_syntax_checker import SourceSyntaxChecker
from brave_core_sdk.extension_cli.terminal_read_checker import TerminalReadChecker
from brave_core_sdk.extension_cli.workflow_inputs_checker import INPUTS_KEY, WorkflowInputsChecker


def _trees(source: str) -> list[tuple[str, ast.Module]]:
    return [("src/pkg/mod.py", ast.parse(source))]


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_command_with_valid_name_and_summary_passes() -> None:
    source = 'CliCommand(name="greet:hello", summary="Says hello")'
    assert CommandDeclarationChecker().check(_trees(source)) == []


def test_command_with_invalid_name_is_an_error() -> None:
    diagnostics = CommandDeclarationChecker().check(_trees('CliCommand(name="Bad Name", summary="x")'))
    assert [item.field for item in diagnostics] == ["name"]


def test_command_without_summary_is_an_error() -> None:
    diagnostics = CommandDeclarationChecker().check(_trees('CliCommand(name="greet:hello")'))
    assert [item.field for item in diagnostics] == ["summary"]


def test_entry_name_matching_manifest_passes() -> None:
    source = 'class Ext(Base):\n    def __init__(self):\n        super().__init__(name="right")\n'
    diagnostics = EntryNameChecker().check(ast.parse(source), "src/x.py", "Ext", "right", "extension.yaml")
    assert diagnostics == []


def test_entry_name_differing_from_manifest_is_an_error() -> None:
    source = 'class Ext(Base):\n    def __init__(self):\n        super().__init__(name="wrong")\n'
    diagnostics = EntryNameChecker().check(ast.parse(source), "src/x.py", "Ext", "right", "extension.yaml")
    assert len(diagnostics) == 1


def test_entry_name_supplied_by_base_class_is_not_an_error() -> None:
    source = "class Ext(HarnessBase):\n    def __init__(self):\n        super().__init__()\n"
    diagnostics = EntryNameChecker().check(ast.parse(source), "src/x.py", "Ext", "right", "extension.yaml")
    assert diagnostics == []


def test_print_in_command_module_is_an_error() -> None:
    source = 'CliCommand(name="greet:hello", summary="Says hello")\nprint("hello")\n'
    assert len(HandlerPrintChecker().check(_trees(source))) == 1


def test_print_outside_command_module_is_not_checked() -> None:
    assert HandlerPrintChecker().check(_trees('print("hello")')) == []


def test_cli_result_text_passes_handler_print_check() -> None:
    assert HandlerPrintChecker().check(_trees('CliResult(text="hello")')) == []


def test_terminal_input_call_is_an_error() -> None:
    assert len(TerminalReadChecker().check(_trees('value = input("name? ")'))) == 1


def test_stdin_read_is_an_error() -> None:
    assert len(TerminalReadChecker().check(_trees("import sys\ndata = sys.stdin.read()\n"))) == 1


def test_code_without_terminal_reads_passes() -> None:
    assert TerminalReadChecker().check(_trees("value = 1\n")) == []


def test_declared_output_type_used_in_source_passes() -> None:
    diagnostics = OutputTypesChecker().check(_trees('x = "report"'), ["report"], "extension.yaml")
    assert diagnostics == []


def test_undeclared_output_type_is_an_error() -> None:
    diagnostics = OutputTypesChecker().check(_trees('x = "report"'), ["report", "other"], "extension.yaml")
    assert [item.message for item in diagnostics] == ["output type 'other' is not used in src/"]


def test_secret_setting_with_value_is_an_error() -> None:
    document = {"settings": {"api_key": "abc123"}}
    assert len(SecretSettingChecker().check(document, "config.yaml")) == 1


def test_secret_setting_without_value_passes() -> None:
    document = {"settings": {"api_key": ""}}
    assert SecretSettingChecker().check(document, "config.yaml") == []


def test_url_setting_named_like_token_passes() -> None:
    document = {"auth": {"token_url": "https://example.test/token"}}
    assert SecretSettingChecker().check(document, "config.yaml") == []


def test_internal_import_is_an_error_outside_host_route(tmp_path: Path) -> None:
    root = tmp_path / "my-extension"
    _write(root, "src/my_extension/mod.py", "import brave.engine\n")
    diagnostics = InternalImportChecker().check(root, "my-extension")
    assert len(diagnostics) == 1


def test_internal_import_is_allowed_on_host_route_for_foundational_extension(tmp_path: Path) -> None:
    root = tmp_path / "extensions" / "brave_tui"
    _write(root, "src/brave_tui/mod.py", "import brave.engine\n")
    assert InternalImportChecker().check(root, "brave_tui") == []


def test_host_route_does_not_apply_outside_foundational_extensions(tmp_path: Path) -> None:
    root = tmp_path / "examples" / "brave_tui"
    _write(root, "src/brave_tui/mod.py", "import brave.engine\n")
    assert len(InternalImportChecker().check(root, "brave_tui")) == 1


def test_workflow_with_valid_inputs_passes(tmp_path: Path) -> None:
    _write(tmp_path, "workflows/flow.yaml", f'metadata:\n  {INPUTS_KEY}: \'{{"name": "x"}}\'\n')
    assert WorkflowInputsChecker().check(tmp_path) == []


def test_workflow_with_invalid_inputs_is_an_error(tmp_path: Path) -> None:
    _write(tmp_path, "workflows/flow.yaml", f"metadata:\n  {INPUTS_KEY}: 'not json'\n")
    assert len(WorkflowInputsChecker().check(tmp_path)) == 1


def test_source_with_syntax_error_is_an_error(tmp_path: Path) -> None:
    _write(tmp_path, "src/pkg/bad.py", "def (\n")
    diagnostics = SourceSyntaxChecker().check(tmp_path)
    assert len(diagnostics) == 1
    assert diagnostics[0].file == "src/pkg/bad.py"


def test_valid_source_has_no_syntax_error(tmp_path: Path) -> None:
    _write(tmp_path, "src/pkg/good.py", "value = 1\n")
    assert SourceSyntaxChecker().check(tmp_path) == []
