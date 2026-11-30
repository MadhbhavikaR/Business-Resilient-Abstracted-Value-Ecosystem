"""Turn an analysis file into a generated extension project."""

from __future__ import annotations

from pathlib import Path

from brave_site_extender.brave_site_extender_analysis_reader import AnalysisReader
from brave_site_extender.brave_site_extender_generated_extension import GeneratedExtension
from brave_site_extender.brave_site_extender_name_rule import ExtensionNameRule
from brave_site_extender.brave_site_extender_operation_namer import OperationNamer
from brave_site_extender.brave_site_extender_operation_planner import OperationPlanner
from brave_site_extender.brave_site_extender_project_writer import ProjectWriter
from brave_site_extender.brave_site_extender_sample_body import SampleBody


class ExtensionGenerator:
    """Build a generated extension from ``analysis.yaml`` and write it to disk."""

    def generate(self, analysis_path: Path, base_url: str, name: str, output_dir: Path) -> Path:
        """Write the project to ``output_dir/<name>`` and return that folder.

        Raises ``ValueError`` when the name, the base URL, or the target folder is invalid.
        """
        name = ExtensionNameRule.check(name)
        base_url = _check_base_url(base_url)
        target = output_dir / name
        if target.exists() and any(target.iterdir()):
            raise ValueError(
                f"target '{target}' is not empty. fix: use a new name or remove the files in that folder"
            )
        analysis = AnalysisReader.read(analysis_path)
        extension = self._build(analysis, name, base_url)
        ProjectWriter().write(extension, target)
        return target

    @staticmethod
    def _build(analysis: dict, name: str, base_url: str) -> GeneratedExtension:
        pages = [page for page in analysis["pages"] if page.get("path")]
        page_order = {page["path"]: index for index, page in enumerate(pages)}
        calls = [*analysis["matched_calls"], *analysis["unmatched_calls"]]
        calls.sort(key=lambda call: page_order.get(call.get("page"), len(page_order)))
        planner = OperationPlanner(OperationNamer(), SampleBody())
        return GeneratedExtension(
            name=name,
            package=ExtensionNameRule.package(name),
            class_prefix=ExtensionNameRule.class_prefix(name),
            base_url=base_url,
            start_path=str(analysis["start_path"]),
            pages=tuple((str(page["path"]), str(page.get("title", ""))) for page in pages),
            transitions=tuple(
                (str(item["from"]), str(item["to"]), str(item.get("trigger", "")))
                for item in analysis["transitions"]
            ),
            operations=tuple(planner.plan(calls)),
        )


def _check_base_url(base_url: str) -> str:
    candidate = base_url.strip().rstrip("/")
    if not candidate.startswith(("http://", "https://")):
        raise ValueError(
            f"base_url '{base_url}' is not a URL. fix: pass the API host, for example https://api.example.com"
        )
    return candidate
