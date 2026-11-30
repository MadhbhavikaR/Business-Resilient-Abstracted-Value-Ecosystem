"""Builds the BSML markup for the proxy list page from the current list contents."""

from __future__ import annotations

from collections.abc import Sequence
from xml.sax.saxutils import escape

NONE_VALUE = "-"


class BraveProxySettingsMarkup:
    """Render the two side-by-side lists and the move buttons as BSML."""

    def render(self, whitelist: Sequence[str], blacklist: Sequence[str], feedback: str) -> str:
        return (
            '<screen id="brave-proxy-settings-screen">\n'
            '  <section id="brave-proxy-settings">\n'
            '    <h2 id="brave-proxy-title">Proxy extension lists</h2>\n'
            '    <p id="brave-proxy-hint">Select a name, then press &gt; or &lt;. Close: Esc</p>\n'
            '    <div id="brave-proxy-columns">\n'
            '      <section id="brave-proxy-blacklist-column">\n'
            "        <h3>Blacklist: not proxied</h3>\n"
            f'        <ul id="blacklist" onchange="change">{self._items(blacklist)}</ul>\n'
            "      </section>\n"
            '      <section id="brave-proxy-move-column">\n'
            '        <button id="move-right">&gt;</button>\n'
            '        <button id="move-left">&lt;</button>\n'
            "      </section>\n"
            '      <section id="brave-proxy-whitelist-column">\n'
            "        <h3>Whitelist: proxied</h3>\n"
            f'        <ul id="whitelist" onchange="change">{self._items(whitelist)}</ul>\n'
            "      </section>\n"
            "    </div>\n"
            f'    <p id="brave-proxy-feedback">{escape(feedback)}</p>\n'
            '    <button id="close">Close</button>\n'
            "  </section>\n"
            "</screen>\n"
        )

    @staticmethod
    def _items(names: Sequence[str]) -> str:
        if not names:
            return f'<li value="{NONE_VALUE}">(none)</li>'
        return "".join(f'<li value="{_attribute(name)}">{escape(name)}</li>' for name in names)


def _attribute(text: str) -> str:
    return escape(text, {'"': "&quot;"})
