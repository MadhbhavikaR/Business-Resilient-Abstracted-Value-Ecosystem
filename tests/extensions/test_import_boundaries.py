"""Import boundary policy checks for extension-facing code."""

from __future__ import annotations

from pathlib import Path


def _python_files(root: Path) -> list[Path]:
    return sorted(
        path for path in root.rglob("*.py") if path.is_file() and "tests" not in path.relative_to(root).parts
    )


def _assert_no_patterns(paths: list[Path], banned_patterns: tuple[str, ...]) -> None:
    violations: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for pattern in banned_patterns:
            if pattern in text:
                violations.append(f"{path}: contains '{pattern}'")
    assert not violations, "\n".join(violations)


def test_cli_and_hybrid_extensions_use_only_sdks() -> None:
    repo = Path(__file__).resolve().parents[2]
    example_roots = [
        path
        for path in (repo / "examples" / "extensions").iterdir()
        if path.is_dir() and (path / "extension.yaml").is_file()
    ]
    targets = [
        repo / "extensions" / "brave-auth",
        repo / "extensions" / "brave-http-client",
        *example_roots,
    ]
    paths = [file for root in targets for file in _python_files(root)]
    _assert_no_patterns(
        paths,
        (
            "from brave.",
            "import brave.",
            "from textual.",
            "import textual",
        ),
    )


def test_brave_core_sdk_does_not_depend_on_runtime_or_textual() -> None:
    repo = Path(__file__).resolve().parents[2]
    paths = _python_files(repo / "src" / "brave_core_sdk")
    _assert_no_patterns(
        paths,
        (
            "from brave.",
            "import brave.",
            "from textual.",
            "import textual",
            "from tui_",
            "import tui_",
        ),
    )


def test_brave_tui_sdk_does_not_depend_on_core_runtime() -> None:
    repo = Path(__file__).resolve().parents[2]
    paths = _python_files(repo / "src" / "brave_tui_sdk")
    _assert_no_patterns(
        paths,
        (
            "from brave.",
            "import brave.",
            "from tui_",
            "import tui_",
        ),
    )


def test_agents_sdk_does_not_depend_on_workflows_or_textual() -> None:
    repo = Path(__file__).resolve().parents[2]
    paths = _python_files(repo / "src" / "brave_agents_sdk")
    _assert_no_patterns(
        paths,
        (
            "from brave.",
            "import brave.",
            "from brave_workflows",
            "import brave_workflows",
            "from textual.",
            "import textual",
        ),
    )


def test_workflows_does_not_depend_on_agents_sdk_or_harnesses() -> None:
    repo = Path(__file__).resolve().parents[2]
    paths = _python_files(repo / "extensions" / "brave-workflows")
    _assert_no_patterns(
        paths,
        (
            "brave_agents_sdk",
            "brave_harness_",
            "from agents",
            "import agents",
        ),
    )


def test_harness_add_ons_do_not_depend_on_workflows() -> None:
    repo = Path(__file__).resolve().parents[2]
    add_ons = [
        repo / "extensions" / "brave-harness-copilot",
    ]
    paths = [file for root in add_ons for file in _python_files(root)]
    _assert_no_patterns(
        paths,
        (
            "from brave_workflows",
            "import brave_workflows",
            "from brave.",
            "import brave.",
        ),
    )
