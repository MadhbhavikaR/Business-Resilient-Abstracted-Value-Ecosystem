from textual.css.query import NoMatches


class StaleChromeApp:
    locked_mode = False

    def set_footer_contributions(self, _contributions: object) -> None:
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")

    def set_footer_icons(self, _icons: object) -> None:
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")

    def set_footer_runtime_center(self, _text: str) -> None:
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")
