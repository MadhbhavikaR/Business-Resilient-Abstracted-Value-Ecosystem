"""Fixture matrix for every Mermaid family currently supported by BRAVE."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession


# The flowchart fixture mirrors the syntax emitted by BRAVE's browser-CDP
# MermaidRenderer: quoted edge labels, escaped line breaks, and explicit IDs.
CASES = (
    (
        "flowchart",
        'flowchart LR\n    p_home["Home\\n/"]\n    p_home -->|"open"| p_settings["Settings"]\n',
        2,
    ),
    (
        "state",
        "stateDiagram-v2\n[*] --> Ready\nReady --> Running : start\nRunning --> [*]\n",
        4,
    ),
    (
        "er",
        "erDiagram\nCUSTOMER ||--o{ ORDER : places\nCUSTOMER {\n string name\n int id PK\n}\n",
        2,
    ),
    (
        "class",
        "classDiagram\nclass Animal {\n +int age\n}\nAnimal <|-- Duck : extends\n",
        2,
    ),
    (
        "sequence",
        "sequenceDiagram\nparticipant A as Alice\nparticipant B as Bob\nA->>B: Hello\nB-->>A: Hi\n",
        2,
    ),
    (
        "architecture",
        "architecture-beta\ngroup cloud(cloud)[Cloud]\n"
        "service api(server)[API] in cloud\nservice db(database)[Database] in cloud\n"
        "api:R --> L:db\n",
        2,
    ),
    (
        "block",
        "block-beta\ncolumns 2\nA[API]\nB[Database]\nA --> B\n",
        2,
    ),
    (
        "mindmap",
        "mindmap\n  root((Platform))\n    Services\n      API\n    Clients\n",
        4,
    ),
)


@pytest.mark.parametrize(("diagram_type", "source", "expected_items"), CASES)
def test_supported_diagram_fixture_parses_renders_and_exposes_interactive_items(
    diagram_type: str,
    source: str,
    expected_items: int,
) -> None:
    service = CanvasService()
    options = CanvasRenderOptions()
    diagram = service.parse(source, options)
    rendered = service.render(source, options)

    assert rendered.lines
    assert rendered.width > 0
    assert rendered.height > 0

    session = CanvasViewerSession(service, diagram, options, rendered.detail)
    if isinstance(diagram, CanvasSequenceDiagram):
        assert len(diagram.events) == expected_items
    else:
        assert len(diagram.nodes) == expected_items
    assert len(session.regions) == expected_items, diagram_type
