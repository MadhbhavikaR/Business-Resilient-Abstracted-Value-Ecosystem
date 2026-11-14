"""Project validation for extension directories: manifest, SDK range, entry point, layout."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import yaml

from brave_core_sdk.extension_cli.command_declaration_checker import CommandDeclarationChecker
from brave_core_sdk.extension_cli.config_file_checker import ConfigFileChecker
from brave_core_sdk.extension_cli.dependency_declaration_checker import (
    DependencyDeclarationChecker,
)
from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic
from brave_core_sdk.extension_cli.duplicate_yaml_key_error import DuplicateYamlKeyError
from brave_core_sdk.extension_cli.entry_name_checker import EntryNameChecker
from brave_core_sdk.extension_cli.extension_source_files import ExtensionSourceFiles
from brave_core_sdk.extension_cli.handler_print_checker import HandlerPrintChecker
from brave_core_sdk.extension_cli.internal_import_checker import InternalImportChecker
from brave_core_sdk.extension_cli.manifest_document import find_manifest, read_manifest_document
from brave_core_sdk.extension_cli.manifest_schema_checker import ManifestSchemaChecker
from brave_core_sdk.extension_cli.output_types_checker import OutputTypesChecker
from brave_core_sdk.extension_cli.package_namespace_checker import PackageNamespaceChecker
from brave_core_sdk.extension_cli.sdk_range import default_sdk_range, sdk_range_problem
from brave_core_sdk.extension_cli.secret_setting_checker import SecretSettingChecker
from brave_core_sdk.extension_cli.settings_schema_checker import SettingsSchemaChecker
from brave_core_sdk.extension_cli.source_syntax_checker import SourceSyntaxChecker
from brave_core_sdk.extension_cli.strict_yaml_loader import load_strict_yaml
from brave_core_sdk.extension_cli.terminal_read_checker import TerminalReadChecker
from brave_core_sdk.extension_cli.validation_result import ValidationResult
from brave_core_sdk.extension_cli.workflow_inputs_checker import WorkflowInputsChecker

from brave_core_sdk import SDK_VERSION


def _duplicate_key_diagnostic(file_name: str, exc: DuplicateYamlKeyError) -> Diagnostic:
    """Return the error for a repeated key, naming the key and both lines."""
    detail = f"line {exc.first_line} and line {exc.line}"
    return Diagnostic(
        severity=ERROR,
        file=file_name,
        field=exc.key,
        message=f"key is set twice ({detail}); one value would be lost",
        fix=f"Delete one of the two '{exc.key}' entries in {file_name}, then run validate again.",
    )


class ExtensionValidator:
    """Check one extension directory and collect every problem with a fix."""

    def __init__(
        self,
        sdk_version: str = SDK_VERSION,
        schema_checker: ManifestSchemaChecker | None = None,
        config_checker: ConfigFileChecker | None = None,
        settings_checker: SettingsSchemaChecker | None = None,
    ) -> None:
        """Use the installed SDK version and the SDK schemas by default."""
        self._sdk_version: str = sdk_version
        self._schema_checker: ManifestSchemaChecker = schema_checker or ManifestSchemaChecker()
        self._config_checker: ConfigFileChecker = config_checker or ConfigFileChecker()
        self._settings_checker: SettingsSchemaChecker = settings_checker or SettingsSchemaChecker()

    def validate(self, root: Path) -> ValidationResult:
        """Validate the extension in ``root`` and return all diagnostics."""
        result = ValidationResult()
        manifest_path = find_manifest(root)
        if manifest_path is None:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="extension.yaml",
                    field="-",
                    message=f"no extension manifest found in {root}",
                    fix=(
                        "Run 'brave-core-sdk extension init <dir>', "
                        "or run this command inside an extension directory."
                    ),
                )
            )
            return result

        file_name = manifest_path.name
        try:
            document = read_manifest_document(manifest_path)
        except DuplicateYamlKeyError as exc:
            result.add(_duplicate_key_diagnostic(file_name, exc))
            return result
        except (yaml.YAMLError, json.JSONDecodeError) as exc:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field="-",
                    message=f"file is not valid YAML or JSON: {exc}",
                    fix=f"Fix the syntax in {file_name}, then run validate again.",
                )
            )
            return result

        for diagnostic in self._schema_checker.check(document, file_name):
            result.add(diagnostic)
        self._check_config(root, result)
        if not result.is_valid or not isinstance(document, dict):
            return result

        self._check_sdk_range(document, file_name, result)
        self._check_entry_point(root, document, file_name, result)
        self._check_layout(root, result)
        self._check_package_namespace(root, document, result)
        self._check_dependencies(root, result)
        self._check_source(root, document, file_name, result)
        return result

    def _check_dependencies(self, root: Path, result: ValidationResult) -> None:
        for diagnostic in DependencyDeclarationChecker().check(root):
            result.add(diagnostic)

    def _check_source(
        self, root: Path, document: dict[str, object], file_name: str, result: ValidationResult
    ) -> None:
        """Run the source checks: syntax, entry name, commands, terminal, imports, outputs, workflows."""
        for diagnostic in SourceSyntaxChecker().check(root):
            result.add(diagnostic)
        trees = ExtensionSourceFiles.trees(root)
        self._check_entry_name(trees, document, file_name, result)
        for diagnostic in CommandDeclarationChecker().check(trees):
            result.add(diagnostic)
        for diagnostic in HandlerPrintChecker().check(trees):
            result.add(diagnostic)
        for diagnostic in TerminalReadChecker().check(trees):
            result.add(diagnostic)
        for diagnostic in InternalImportChecker().check(root, str(document.get("name", ""))):
            result.add(diagnostic)
        output_types = document.get("output_types")
        if isinstance(output_types, list) and all(isinstance(item, str) for item in output_types):
            for diagnostic in OutputTypesChecker().check(trees, output_types, file_name):
                result.add(diagnostic)
        for diagnostic in WorkflowInputsChecker().check(root):
            result.add(diagnostic)

    @staticmethod
    def _check_entry_name(
        trees: list[tuple[str, ast.Module]],
        document: dict[str, object],
        file_name: str,
        result: ValidationResult,
    ) -> None:
        name = document.get("name")
        module_path, _, class_name = str(document["entry_point"]).partition(":")
        parts = module_path.split(".")
        candidates = {f"src/{'/'.join(parts)}.py", f"src/{'/'.join(parts)}/__init__.py"}
        for relative, tree in trees:
            if relative in candidates and isinstance(name, str):
                for diagnostic in EntryNameChecker().check(tree, relative, class_name, name, file_name):
                    result.add(diagnostic)

    def _check_package_namespace(
        self, root: Path, document: dict[str, object], result: ValidationResult
    ) -> None:
        name = document.get("name")
        if not isinstance(name, str):
            return
        for diagnostic in PackageNamespaceChecker().check(root, name):
            result.add(diagnostic)

    def _check_config(self, root: Path, result: ValidationResult) -> None:
        config_path = root / "config.yaml"
        if not config_path.is_file():
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="config.yaml",
                    field="-",
                    message="config.yaml is missing",
                    fix=(
                        "Create config.yaml in the extension root with a settings_schema "
                        "block, or run 'brave-core-sdk extension init' in a new directory."
                    ),
                )
            )
            return
        try:
            document = load_strict_yaml(config_path.read_text(encoding="utf-8"))
        except DuplicateYamlKeyError as exc:
            result.add(_duplicate_key_diagnostic("config.yaml", exc))
            return
        except yaml.YAMLError as exc:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="config.yaml",
                    field="-",
                    message=f"file is not valid YAML: {exc}",
                    fix="Fix the syntax in config.yaml, then run validate again.",
                )
            )
            return
        for diagnostic in self._config_checker.check(document, "config.yaml"):
            result.add(diagnostic)
        for diagnostic in self._settings_checker.check(document, "config.yaml"):
            result.add(diagnostic)
        for diagnostic in SecretSettingChecker().check(document, "config.yaml"):
            result.add(diagnostic)

    def _check_sdk_range(self, document: dict, file_name: str, result: ValidationResult) -> None:
        suggested = default_sdk_range(self._sdk_version)
        if "sdk" not in document:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field="sdk",
                    message="no SDK range declared",
                    fix=(
                        f"Add 'sdk: \"{suggested}\"' to {file_name} "
                        "to pin the SDK versions this extension supports."
                    ),
                )
            )
            return
        problem = sdk_range_problem(str(document["sdk"]), self._sdk_version)
        if problem is not None:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field="sdk",
                    message=problem,
                    fix=(
                        f"Set 'sdk: \"{suggested}\"' to match the installed SDK, "
                        "or install a brave-core-sdk that matches the range."
                    ),
                )
            )

    def _check_entry_point(
        self, root: Path, document: dict, file_name: str, result: ValidationResult
    ) -> None:
        entry_point = str(document["entry_point"])
        module_path, _, class_name = entry_point.partition(":")
        base = root.joinpath("src", *module_path.split("."))
        candidates = [base.with_name(base.name + ".py"), base / "__init__.py"]
        module_file = next((candidate for candidate in candidates if candidate.is_file()), None)
        if module_file is None:
            expected = candidates[0].relative_to(root).as_posix()
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field="entry_point",
                    message=f"module '{module_path}' was not found under src/",
                    fix=(
                        f"Create {expected} that defines class {class_name}, "
                        "or change entry_point to an existing module."
                    ),
                )
            )
            return

        relative = module_file.relative_to(root).as_posix()
        try:
            tree = ast.parse(module_file.read_text(encoding="utf-8"), filename=relative)
        except SyntaxError as exc:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=relative,
                    field="-",
                    message=f"syntax error at line {exc.lineno}: {exc.msg}",
                    fix=f"Fix the syntax error in {relative}.",
                )
            )
            return
        defined = {node.name for node in tree.body if isinstance(node, ast.ClassDef)}
        if class_name not in defined:
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file=file_name,
                    field="entry_point",
                    message=f"class '{class_name}' is not defined in {relative}",
                    fix=(
                        f"Define 'class {class_name}(ExtensionContract)' in {relative}, "
                        "or fix the class name in entry_point."
                    ),
                )
            )

    def _check_layout(self, root: Path, result: ValidationResult) -> None:
        if not (root / "src").is_dir():
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="src/",
                    field="-",
                    message="source directory is missing",
                    fix="Create src/ and put the extension package inside it.",
                )
            )
        help_index = root / "resources" / "help" / "README.md"
        if not help_index.is_file():
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="resources/help/README.md",
                    field="-",
                    message="manual index is missing",
                    fix=("Create resources/help/README.md with a short description of the extension."),
                )
            )
        if not (root / "tests").is_dir():
            result.add(
                Diagnostic(
                    severity=ERROR,
                    file="tests/",
                    field="-",
                    message="no tests directory",
                    fix=(
                        "Create tests/ with pytest tests, "
                        "so 'brave-core-sdk extension test' has tests to run."
                    ),
                )
            )
