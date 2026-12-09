#!/usr/bin/env python3
"""Generate an honest, test-result-backed Serverless Workflow scenario report."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def _load_results(path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()
    results: dict[str, str] = {}
    for case in root.iter("testcase"):
        name = case.attrib.get("name", "").split("[", 1)[0]
        if not name:
            continue
        if case.find("failure") is not None or case.find("error") is not None:
            status = "failed"
        elif case.find("skipped") is not None:
            status = "skipped"
        else:
            status = "passed"
        previous = results.get(name)
        if previous == "failed" or status == "failed":
            results[name] = "failed"
        elif previous == "skipped" or status == "skipped":
            results[name] = "skipped"
        else:
            results[name] = "passed"
    return results


def build_report(manifest: dict[str, Any], results: dict[str, str]) -> dict[str, Any]:
    scenarios = []
    for scenario in manifest["scenarios"]:
        observed = {test: results.get(test, "not-run") for test in scenario["tests"]}
        statuses = set(observed.values())
        status = "failed" if "failed" in statuses else (
            "not-run" if "not-run" in statuses else (
                "skipped" if "skipped" in statuses else "passed"
            )
        )
        scenarios.append({**scenario, "status": status, "test_results": observed})
    failed = sum(item["status"] == "failed" for item in scenarios)
    passed = sum(item["status"] == "passed" for item in scenarios)
    not_run = sum(item["status"] in {"not-run", "skipped"} for item in scenarios)
    return {
        "specification": manifest["specification"],
        "suite": manifest["suite"],
        "suite_status": manifest.get("suite_status", "partial"),
        "source_note": manifest.get("source_note", ""),
        "scenario_count": len(scenarios),
        "passed": passed,
        "failed": failed,
        "not_run_or_skipped": not_run,
        "scenarios": scenarios,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# {report['specification']} conformance scenario report",
        "",
        f"- Suite: {report['suite']}",
        f"- Suite completeness: **{report['suite_status']}**",
        f"- Scenarios: {report['scenario_count']}",
        f"- Passed: {report['passed']}",
        f"- Failed: {report['failed']}",
        f"- Not run or skipped: {report['not_run_or_skipped']}",
        "",
        f"> {report['source_note']}",
        "",
        "| Scenario | Result | Requirement |",
        "|---|---|---|",
    ]
    for scenario in report["scenarios"]:
        lines.append(
            f"| `{scenario['id']}` | **{scenario['status']}** | {scenario['requirement']} |"
        )
        for test, status in scenario["test_results"].items():
            lines.append(f"| ↳ `{test}` | {status} | |")
    lines.extend(
        [
            "",
            "This report reflects only the explicitly mapped BRAVE regression scenarios. "
            "A passing subset is not a claim of complete Serverless Workflow 1.0.0 conformance.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = build_report(manifest, _load_results(args.junit))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_markdown(report), encoding="utf-8")
    args.output.with_suffix(".json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(render_markdown(report))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
