"""Tests for the canvas:render and canvas:validate commands and the auto-fit rules."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from brave_core_sdk import CliCommand, CliResult

from rich.text import Text

from brave_tui.brave_tui_tui_ext import TuiExtension
from brave_tui.tui_canvas.brave_tui_canvas_cli_commands import CanvasCliCommands
from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_sequence_renderer import CanvasSequenceRenderer
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

CONFIG_PATH = Path(__file__).resolve().parents[3] / "extensions" / "brave_tui" / "config.yaml"
FLOW = "flowchart TD\nA[Start] --> B{Ok?}\nB -->|yes| C[Done]\n"


def _settings() -> dict[str, object]:
    data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    return {key: data[key] for key in ("canvas_default_theme", "canvas_default_zoom")}


def _command(name: str) -> CliCommand:
    commands = CanvasCliCommands(CanvasService())
    return next(c for c in commands.commands(_settings()) if c.name == name)


def _args(command: CliCommand, **overrides: str) -> dict[str, str]:
    values = {p.name: (p.default or "") for p in command.parameters}
    values.update(overrides)
    return values


def _render(**overrides: str) -> CliResult:
    return _command("canvas:render").handler(_args(_command("canvas:render"), **overrides))


STATE = """stateDiagram-v2
[*] --> Still
Still --> Moving : push
Moving --> Still
state Busy {
  [*] --> Working
  Working --> [*]
}
Still --> [*]
"""


def test_state_diagram_parses_transitions_and_start_end_states() -> None:
    diagram = CanvasService().validate(STATE)
    start = "__start_root"
    assert start in diagram.nodes
    assert diagram.nodes[start].label == "●"
    assert ("Still", "Moving", "push") in [(e.source, e.target, e.label) for e in diagram.edges]


def test_composite_state_becomes_a_subgraph_with_its_members() -> None:
    diagram = CanvasService().validate(STATE)
    assert "Busy" in diagram.subgraphs
    assert "Working" in diagram.subgraphs["Busy"].members
    assert "__start_Busy" in diagram.subgraphs["Busy"].members


def test_state_diagram_renders_state_names_as_text() -> None:
    result = CanvasService().render(STATE, CanvasRenderOptions(ascii_only=True))
    text = "\n".join(line.plain for line in result.lines)
    assert "Still" in text
    assert "Moving" in text


def test_transition_to_composite_state_fails_as_unsupported() -> None:
    source = "stateDiagram-v2\nstate Busy {\n  Working --> Done\n}\nStill --> Busy\n"
    with pytest.raises(CanvasError) as raised:
        CanvasService().validate(source)
    assert raised.value.category is CanvasErrorCategory.UNSUPPORTED


ER = """erDiagram
CUSTOMER ||--o{ ORDER : places
CUSTOMER {
  string name
  int id PK
}
ORDER }|..|{ ITEM : contains
"""


def test_er_diagram_keeps_attributes_and_cardinality_labels() -> None:
    diagram = CanvasService().validate(ER)
    assert diagram.nodes["CUSTOMER"].label_lines == ("CUSTOMER", "string name", "int id PK")
    places = next(edge for edge in diagram.edges if edge.target == "ORDER")
    assert places.label == "||--o{ places"
    assert places.arrow is False


def test_er_non_identifying_relation_is_dotted() -> None:
    diagram = CanvasService().validate(ER)
    contains = next(edge for edge in diagram.edges if edge.target == "ITEM")
    assert contains.style is CanvasLineStyle.DOTTED


CLASS = """classDiagram
direction LR
class Animal {
  +int age
  +isMammal() bool
}
Animal <|-- Duck : extends
Animal : +String name
Duck ..> Egg
Duck *-- Wing
"""


def test_class_diagram_puts_members_in_the_class_label() -> None:
    diagram = CanvasService().validate(CLASS)
    assert diagram.direction is CanvasDirection.LR
    assert diagram.nodes["Animal"].label_lines == (
        "Animal",
        "+int age",
        "+isMammal() bool",
        "+String name",
    )


def test_class_relations_map_arrows_and_styles() -> None:
    diagram = CanvasService().validate(CLASS)
    edges = {(e.source, e.target): e for e in diagram.edges}
    assert edges[("Animal", "Duck")].arrow is True
    assert edges[("Animal", "Duck")].label == "extends"
    assert edges[("Duck", "Egg")].style is CanvasLineStyle.DOTTED
    assert edges[("Duck", "Wing")].arrow is False


def test_class_block_that_is_not_closed_fails_as_parse_error() -> None:
    with pytest.raises(CanvasError) as raised:
        CanvasService().validate("classDiagram\nclass Animal {\n  +int age\n")
    assert raised.value.category is CanvasErrorCategory.PARSE


SEQUENCE = """sequenceDiagram
    participant A as Alice
    actor B as Bob
    A->>B: Hello
    B-->>A: Hi back
    A->B: plain
    Note over A,B: greeting
    B->>B: think
"""


def test_sequence_diagram_keeps_participant_labels_and_message_arrows() -> None:
    diagram = CanvasService().validate(SEQUENCE)
    assert diagram.participants == {"A": "Alice", "B": "Bob"}
    messages = [event for event in diagram.events if event.kind == "message"]
    assert [event.arrow for event in messages] == [True, True, False, True]
    assert messages[1].style is CanvasLineStyle.DOTTED


def test_sequence_self_message_keeps_every_lifeline_on_its_row() -> None:
    text = CanvasService().render(SEQUENCE, CanvasRenderOptions()).to_plain()
    row = next(line for line in text.splitlines() if "think" in line)
    assert row.count("│") == 2


def test_sequence_direction_option_is_rejected_with_a_fix_line() -> None:
    with pytest.raises(CanvasError) as raised:
        CanvasService().parse(SEQUENCE, CanvasRenderOptions(direction="LR"))
    assert raised.value.category is CanvasErrorCategory.UNSUPPORTED
    assert raised.value.fix


def test_sequence_viewer_selects_each_event_in_order() -> None:
    session = CanvasViewerSession(CanvasService(), CanvasService().validate(SEQUENCE), CanvasRenderOptions())
    assert len(session.regions) == 5
    session.next_node()
    assert session.selected == "event-0"
    session.next_node()
    assert session.selected == "event-1"
    for _ in range(4):
        session.next_node()
    assert session.selected == "event-0"


def test_sequence_viewer_highlights_only_the_selected_event_rows() -> None:
    diagram = CanvasService().validate(SEQUENCE)
    _rows, spans = CanvasSequenceRenderer(CanvasGlyphs(ascii_only=False)).render_with_spans(diagram)
    first, end = spans[0]
    session = CanvasViewerSession(CanvasService(), diagram, CanvasRenderOptions())
    session.select("event-0")

    def reversed_rows(lines: list[Text]) -> list[int]:
        return [i for i, line in enumerate(lines) if any(span.style == "reverse" for span in line.spans)]

    assert reversed_rows(session.lines()) == list(range(first, end))
    assert reversed_rows(session.lines(selected_visible=False)) == []


def test_sequence_viewer_rejects_an_unknown_event_id() -> None:
    session = CanvasViewerSession(CanvasService(), CanvasService().validate(SEQUENCE), CanvasRenderOptions())
    with pytest.raises(ValueError, match="event-99"):
        session.select("event-99")


def test_sequence_viewer_search_finds_an_event_by_text_or_participant() -> None:
    session = CanvasViewerSession(CanvasService(), CanvasService().validate(SEQUENCE), CanvasRenderOptions())
    assert session.search("back")
    assert session.selected == "event-1"
    assert session.search("alice")
    assert session.selected == "event-0"
    assert not session.search("nothing matches")


def test_sequence_viewer_inspect_describes_the_selected_event() -> None:
    session = CanvasViewerSession(CanvasService(), CanvasService().validate(SEQUENCE), CanvasRenderOptions())
    session.select("event-1")
    detail = session.inspect()
    assert "event 2 of 5" in detail
    assert "Bob -> Alice" in detail
    assert "Hi back" in detail


@pytest.fixture
def flow_file(tmp_path: Path) -> str:
    source = tmp_path / "flow.mmd"
    source.write_text(FLOW, encoding="utf-8")
    return str(source)


def test_render_file_with_defaults_uses_normal_detail(flow_file: str) -> None:
    result = _render(file=flow_file)
    assert result.exit_code == 0
    assert "Start" in result.text and "Done" in result.text
    assert result.data["detail"] == CanvasDetailLevel.NORMAL.value


def test_render_ascii_output_has_no_box_drawing_characters(flow_file: str) -> None:
    result = _render(file=flow_file, ascii="true")
    assert result.exit_code == 0
    assert result.text.isascii()


def test_auto_fit_reduces_spacing_before_changing_detail_level() -> None:
    normal = CanvasService().render(FLOW, CanvasRenderOptions(zoom="normal"))
    result = CanvasService().render(FLOW, CanvasRenderOptions(width=normal.width - 1))
    assert result.detail is CanvasDetailLevel.NORMAL
    assert result.width <= normal.width - 1


def test_explicit_zoom_that_does_not_fit_fails_with_terminal_exit_code(flow_file: str) -> None:
    result = _render(file=flow_file, zoom="normal", width="5")
    assert result.exit_code == 6
    assert "fix:" in result.text


def test_missing_file_fails_with_input_exit_code() -> None:
    result = _command("canvas:validate").handler({"file": "/no/such/file.mmd", "encoding": "utf-8"})
    assert result.exit_code == 5
    assert "fix:" in result.text


def test_invalid_source_fails_with_parse_exit_code(tmp_path: Path) -> None:
    source = tmp_path / "bad.mmd"
    source.write_text("not a flowchart\n", encoding="utf-8")
    result = _command("canvas:validate").handler({"file": str(source), "encoding": "utf-8"})
    assert result.exit_code == 2


def test_validate_reports_counts_for_valid_source(flow_file: str) -> None:
    result = _command("canvas:validate").handler({"file": flow_file, "encoding": "utf-8"})
    assert result.exit_code == 0
    assert result.data["nodes"] == 3
    assert result.data["edges"] == 2


def test_non_numeric_width_is_rejected() -> None:
    with pytest.raises(ValueError, match="whole number"):
        _render(width="wide")


def test_cli_defaults_match_config_yaml() -> None:
    render = _command("canvas:render")
    defaults = {p.name: p.default for p in render.parameters}
    assert defaults["theme"] == _settings()["canvas_default_theme"]
    assert defaults["zoom"] == _settings()["canvas_default_zoom"]
    assert defaults["arrow_style"] == "filled"


def test_extension_exposes_canvas_and_tui_control_commands() -> None:
    names = {c.name for c in TuiExtension().cli_commands(_settings())}
    assert names == {
        "canvas:render",
        "canvas:validate",
        "canvas:tui",
        "tui:screen",
        "tui:keys",
        "tui:command",
    }


def test_direction_option_replaces_the_header_direction() -> None:
    diagram = CanvasService().parse("flowchart TD\nA --> B\n", CanvasRenderOptions(direction="LR"))
    assert diagram.direction is CanvasDirection.LR


def test_unknown_direction_is_rejected_with_a_fix_line() -> None:
    with pytest.raises(ValueError, match="fix:"):
        CanvasRenderOptions(direction="up")
