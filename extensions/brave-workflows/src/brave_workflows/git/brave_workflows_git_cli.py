"""Runs git commands in one repository. Each call passes an argument list, never a shell string."""

from __future__ import annotations

import subprocess
from pathlib import Path

from brave_workflows.git.brave_workflows_git_error import GitError

_TIMEOUT_SECONDS = 60
_OK = 0
_NO_HEAD = 1


class GitCli:
    """Thin wrapper around the git executable for one repository root.

    Args:
        executable: Path or name of the git executable.
        repo_root: Top-level directory of the repository.
    """

    def __init__(self, executable: str, repo_root: Path) -> None:
        self._executable = executable
        self._repo_root = repo_root

    @property
    def repo_root(self) -> Path:
        """Top-level directory of the repository."""
        return self._repo_root

    @staticmethod
    def find_repository_root(executable: str, cwd: Path) -> Path | None:
        """Return the repository root that contains ``cwd``, or None when there is none.

        Raises:
            OSError: If the executable cannot start.
        """
        result = subprocess.run(
            [executable, "-C", str(cwd), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
        if result.returncode != _OK:
            return None
        return Path(result.stdout.strip())

    def head(self) -> str:
        """Return the commit id of HEAD, or an empty string when there are no commits."""
        result = self._run(["rev-parse", "--verify", "--quiet", "HEAD"], allowed=(_NO_HEAD,))
        if result.returncode == _NO_HEAD:
            return ""
        return result.stdout.strip()

    def status_paths(self) -> tuple[str, ...]:
        """Return every path that differs from HEAD, including untracked files.

        Renamed and copied entries report both the old and the new path.
        """
        result = self._run(["status", "--porcelain=v1", "-z", "--untracked-files=all"])
        tokens = result.stdout.split("\0")
        paths: list[str] = []
        index = 0
        while index < len(tokens):
            token = tokens[index]
            index += 1
            if len(token) < 4:
                continue
            code = token[:2]
            paths.append(token[3:])
            if "R" in code or "C" in code:
                if index < len(tokens) and tokens[index]:
                    paths.append(tokens[index])
                index += 1
        return tuple(paths)

    def _run(self, args: list[str], allowed: tuple[int, ...] = ()) -> subprocess.CompletedProcess[str]:
        command = [self._executable, "-C", str(self._repo_root), *args]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise GitError(
                f"git {args[0]} could not run: {error}. fix: check that git works in {self._repo_root}"
            ) from error
        if result.returncode != _OK and result.returncode not in allowed:
            raise GitError(
                f"git {args[0]} failed: {result.stderr.strip()}. fix: check the state of "
                f"the repository at {self._repo_root}"
            )
        return result
