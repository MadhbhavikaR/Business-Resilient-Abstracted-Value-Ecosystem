"""Git transaction layer against real temporary repositories."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from brave_workflows.git import brave_workflows_git_transaction_factory as factory_module
from brave_workflows.git.brave_workflows_disabled_git_transaction import DisabledGitTransaction
from brave_workflows.git.brave_workflows_git_cli import GitCli
from brave_workflows.git.brave_workflows_git_error import GitError
from brave_workflows.git.brave_workflows_git_repository_transaction import GitRepositoryTransaction
from brave_workflows.git.brave_workflows_git_snapshot import GitSnapshot
from brave_workflows.git.brave_workflows_git_transaction_factory import GitTransactionFactory

_GIT = "git"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        [_GIT, "-C", str(cwd), "-c", "commit.gpgsign=false", *args],
        check=True,
        capture_output=True,
    )


def _repo(path: Path, commit: bool = True) -> Path:
    path.mkdir(parents=True)
    _git(path, "init", "-q")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "user.name", "test")
    if commit:
        (path / "tracked.txt").write_text("one", encoding="utf-8")
        _git(path, "add", "tracked.txt")
        _git(path, "commit", "-q", "-m", "init")
    return path


def _transaction(repo: Path, runs_dir: Path, run_id: str = "run-1") -> GitRepositoryTransaction:
    run_dir = runs_dir / run_id
    return GitRepositoryTransaction(GitCli(_GIT, repo), run_dir, runs_dir)


def test_reports_modified_and_new_files(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    runs_dir = repo / "runs"
    transaction = _transaction(repo, runs_dir)

    transaction.begin()
    (repo / "tracked.txt").write_text("two", encoding="utf-8")
    (repo / "new.txt").write_text("fresh", encoding="utf-8")
    report = transaction.finish()

    assert report.changed_files == ("new.txt", "tracked.txt")
    assert report.start_head == report.end_head
    assert report.start_head != ""


def test_run_files_inside_repository_are_not_reported(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    runs_dir = repo / "runs"
    transaction = _transaction(repo, runs_dir)

    transaction.begin()
    (runs_dir / "run-1" / "events.jsonl").write_text("{}", encoding="utf-8")
    report = transaction.finish()

    assert report.changed_files == ()


def test_change_made_before_begin_is_not_reported(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    (repo / "tracked.txt").write_text("dirty before run", encoding="utf-8")
    transaction = _transaction(repo, repo / "runs")

    transaction.begin()
    assert transaction.finish().changed_files == ()

    (repo / "tracked.txt").write_text("dirty during run", encoding="utf-8")
    assert transaction.finish().changed_files == ("tracked.txt",)


def test_resumed_run_keeps_first_snapshot(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    runs_dir = repo / "runs"
    _transaction(repo, runs_dir).begin()
    (repo / "tracked.txt").write_text("changed before crash", encoding="utf-8")

    _transaction(repo, runs_dir).begin()
    report = _transaction(repo, runs_dir).finish()

    assert report.changed_files == ("tracked.txt",)


def test_repository_without_commits_is_supported(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", commit=False)
    transaction = _transaction(repo, repo / "runs")

    transaction.begin()
    (repo / "first.txt").write_text("x", encoding="utf-8")
    report = transaction.finish()

    assert report.start_head == ""
    assert report.end_head == ""
    assert report.changed_files == ("first.txt",)


def test_staged_rename_reports_both_paths(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    transaction = _transaction(repo, repo / "runs")

    transaction.begin()
    _git(repo, "mv", "tracked.txt", "renamed.txt")
    report = transaction.finish()

    assert report.changed_files == ("renamed.txt", "tracked.txt")


def test_finish_without_begin_raises(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    transaction = _transaction(repo, repo / "runs")

    with pytest.raises(GitError, match="fix:"):
        transaction.finish()


def test_corrupt_snapshot_raises(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    run_dir = repo / "runs" / "run-1"
    run_dir.mkdir(parents=True)
    (run_dir / "git-transaction.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(GitError, match="not JSON"):
        _transaction(repo, repo / "runs").finish()


def test_snapshot_rejects_wrong_shape() -> None:
    with pytest.raises(GitError, match="wrong shape"):
        GitSnapshot.from_dict({"startHead": 1, "files": {}})


def test_snapshot_round_trip() -> None:
    snapshot = GitSnapshot(start_head="abc", files={"a.txt": "digest"})

    assert GitSnapshot.from_dict(snapshot.to_dict()) == snapshot


def test_factory_returns_repository_transaction_inside_repo(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    factory = GitTransactionFactory(repo / "runs")

    transaction = factory.create(repo / "runs" / "run-1", repo)

    assert isinstance(transaction, GitRepositoryTransaction)
    assert transaction.enabled is True


def test_factory_disables_outside_repository(tmp_path: Path) -> None:
    outside = tmp_path / "plain"
    outside.mkdir()

    transaction = GitTransactionFactory(outside / "runs").create(outside / "runs" / "r", outside)

    assert isinstance(transaction, DisabledGitTransaction)
    assert transaction.enabled is False
    assert "not inside a git repository" in transaction.warning
    assert "fix:" in transaction.warning


def test_factory_disables_when_git_is_missing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(factory_module.shutil, "which", lambda _name: None)

    transaction = GitTransactionFactory(tmp_path / "runs").create(tmp_path / "r", tmp_path)

    assert isinstance(transaction, DisabledGitTransaction)
    assert "git executable not found" in transaction.warning
    assert "fix:" in transaction.warning


def test_disabled_transaction_reports_no_changes() -> None:
    transaction = DisabledGitTransaction("git executable not found. fix: install git")

    transaction.begin()
    report = transaction.finish()

    assert report.changed_files == ()


def test_disabled_transaction_requires_reason() -> None:
    with pytest.raises(ValueError):
        DisabledGitTransaction("")
