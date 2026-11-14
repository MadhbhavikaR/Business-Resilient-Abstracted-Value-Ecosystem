class WorkspaceRuntime:
    commands = None

    def __init__(self) -> None:
        self.owners: list[object] = []

    def show_workspace_markdown_page(self, **kwargs: object) -> None:
        self.owners.append(kwargs.get("owner"))
