"""Dependency-based extension start-order resolution utilities."""

from __future__ import annotations


class ExtensionStartOrderResolver:
    """Resolves extension start order from dependency declarations."""

    @staticmethod
    def resolve(
        names: list[str],
        dependencies_by_name: dict[str, tuple[str, ...]],
    ) -> list[str]:
        """Order extensions so dependencies start before dependents.

        Ties keep registry order. Cycles raise ValueError naming the
        remaining extensions. All dependency names must already exist in
        ``names``.
        """
        ordered: list[str] = []
        started: set[str] = set()
        pending = list(names)
        while pending:
            for index, name in enumerate(pending):
                if all(dep in started for dep in dependencies_by_name[name]):
                    ordered.append(name)
                    started.add(name)
                    del pending[index]
                    break
            else:
                raise ValueError(
                    "circular dependency among extensions: " + ", ".join(sorted(pending))
                )
        return ordered
