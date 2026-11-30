class PopupApp:
    def __init__(self) -> None:
        self.popup_title = ""
        self.popup_markdown = ""

    def show_markdown_popup(self, title: str, markdown: str) -> None:
        self.popup_title = title
        self.popup_markdown = markdown
