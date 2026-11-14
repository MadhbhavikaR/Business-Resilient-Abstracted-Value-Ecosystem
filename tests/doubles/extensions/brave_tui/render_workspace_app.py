class RenderWorkspaceApp:
    def __init__(self) -> None:
        self.rendered: list[dict[str, object]] = []

    def render_workspace_markdown(self, **kwargs: object) -> None:
        self.rendered.append(kwargs)
