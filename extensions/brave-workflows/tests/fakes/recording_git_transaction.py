from brave_workflows.git.brave_workflows_git_change_report import GitChangeReport
from brave_workflows.git.brave_workflows_git_error import GitError
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction


class RecordingGitTransaction(GitTransaction):
    def __init__(self, *, begin_error: str = "", finish_error: str = "") -> None:
        self.calls: list[str] = []
        self._begin_error = begin_error
        self._finish_error = finish_error

    @property
    def enabled(self) -> bool:
        return True

    @property
    def warning(self) -> str:
        return ""

    def begin(self) -> None:
        self.calls.append("begin")
        if self._begin_error:
            raise GitError(self._begin_error)

    def finish(self) -> GitChangeReport:
        self.calls.append("finish")
        if self._finish_error:
            raise GitError(self._finish_error)
        return GitChangeReport(start_head="a", end_head="b", changed_files=("out.txt",))
