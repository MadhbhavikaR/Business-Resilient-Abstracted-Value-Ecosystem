"""BSML samples for the generic component pages in the playground.

GENERIC_COMPONENT_SAMPLES holds the baseline for each component.
GENERIC_VARIANT_SAMPLES holds a variant that changes state, values, options, or
severity. Each value must parse through BsmlWidget, so every page renders live.
Ids follow the `<component>-sample` and `<component>-variant` patterns used by
the page styles.
"""

GENERIC_USECASE_VALUES: dict[str, dict[str, object]] = {
    "textarea": {
        "label": "Notes",
        "baseline": "Baseline flow: execute standard rollout.",
        "variant": "Phase 1: canary in one region. Phase 2: all regions.",
    },
    "checkbox": {"label": "I accept the terms", "baseline": False, "variant": True},
    "switch": {"label": "Send notifications", "baseline": False, "variant": True},
    "radio-group": {"label": "Tier", "baseline": "free", "variant": "pro"},
    "dropdown": {"label": "Team", "baseline": "alpha", "variant": "beta"},
    "time-picker": {"label": "Start time (HH:MM)", "baseline": "10:30", "variant": "09:30"},
    "calendar-picker": {"label": "Scheduled date", "baseline": "2026-10-27", "variant": "2026-12-15"},
    "button": {"label": "Button label", "baseline": "Run", "variant": "Confirm rollout"},
    "progress": {"label": "Progress value", "baseline": 40, "variant": 92},
    "mermaid": {
        "label": "Mermaid source",
        "baseline": "\n".join(
            [
                "flowchart LR",
                "  A[Plan] --> B[Build]",
                "  B --> C{Tests pass?}",
                "  C --> D[Release]",
                "  C --> E[Fix]",
            ]
        ),
        "variant": "\n".join(
            [
                "flowchart LR",
                "  Ingest --> Validate",
                "  Validate -->|valid| Store",
                "  Validate -->|invalid| Reject",
            ]
        ),
        "sized": "\n".join(
            [
                "flowchart TD",
                "  A[Plan release] --> B[Build artifacts]",
                "  B --> C[Run unit tests]",
                "  C --> D[Deploy canary]",
                "  D --> E[Watch metrics]",
                "  E --> F[Promote to all regions]",
            ]
        ),
        "state": "\n".join(
            [
                "stateDiagram-v2",
                "  [*] --> Draft",
                "  Draft --> Review : submit",
                "  Review --> Approved : approve",
                "  Review --> Draft : reject",
                "  Approved --> [*]",
            ]
        ),
        "er": "\n".join(
            [
                "erDiagram",
                "  CUSTOMER ||--o{ ORDER : places",
                "  ORDER ||--|{ LINE_ITEM : contains",
                "  CUSTOMER {",
                "    string name",
                "  }",
            ]
        ),
        "class": "\n".join(
            [
                "classDiagram",
                "  class Animal {",
                "    +int age",
                "    +eat()",
                "  }",
                "  class Duck",
                "  Animal <|-- Duck",
            ]
        ),
        "sequence": "\n".join(
            [
                "sequenceDiagram",
                "  participant U as User",
                "  participant S as Service",
                "  U->>S: Request report",
                "  S-->>U: Report ready",
                "  Note over U,S: Report is cached",
            ]
        ),
    },
}

GENERIC_USECASE_OPTIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "radio-group": (("free", "Free"), ("pro", "Pro"), ("team", "Team")),
    "dropdown": (("alpha", "Alpha"), ("beta", "Beta"), ("gamma", "Gamma")),
}


def _text(component: str, key: str) -> str:
    return str(GENERIC_USECASE_VALUES[component][key])


def _checked(flag: object) -> str:
    return " checked" if flag else ""


def _radio_options(selected: str) -> str:
    return "".join(
        f'<radio value="{value}"{_checked(value == selected)}>{label}</radio>'
        for value, label in GENERIC_USECASE_OPTIONS["radio-group"]
    )


def _dropdown_options() -> str:
    return "".join(
        f'<dropdown-option value="{value}">{label}</dropdown-option>'
        for value, label in GENERIC_USECASE_OPTIONS["dropdown"]
    )


GENERIC_COMPONENT_SAMPLES: dict[str, str] = {
    "textarea": f'<textarea id="textarea-sample" name="notes">{_text("textarea", "baseline")}</textarea>',
    "checkbox": (
        '<checkbox id="checkbox-sample" name="agree"'
        f"{_checked(GENERIC_USECASE_VALUES['checkbox']['baseline'])}>"
        f"{_text('checkbox', 'label')}</checkbox>"
    ),
    "switch": (
        '<hstack id="switch-sample-row">'
        f'<switch id="switch-sample" name="notify"{_checked(GENERIC_USECASE_VALUES["switch"]["baseline"])} />'
        f'<p id="switch-sample-label">{_text("switch", "label")}</p>'
        "</hstack>"
    ),
    "radio-group": (
        f'<radio-group id="radio-group-sample" name="tier">{_radio_options(_text("radio-group", "baseline"))}'
        "</radio-group>"
    ),
    "dropdown": (
        '<dropdown id="dropdown-sample" name="team" prompt="Pick a team" '
        f'value="{_text("dropdown", "baseline")}">'
        f"{_dropdown_options()}"
        "</dropdown>"
    ),
    "time-picker": (
        '<time-picker id="time-picker-sample" name="start_time" '
        f'value="{_text("time-picker", "baseline")}" />'
    ),
    "calendar-picker": (
        '<calendar-picker id="calendar-picker-sample" name="day" '
        f'month="{_text("calendar-picker", "baseline")[:7]}" '
        f'value="{_text("calendar-picker", "baseline")}" />'
    ),
    "table": (
        '<table id="table-sample">'
        '<column key="id" label="ID" sortable />'
        '<column key="qty" label="Qty" format="int" sortable />'
        '<row id="table-sample-row-1"><cell column="id">o-1</cell><cell column="qty">1</cell></row>'
        '<row id="table-sample-row-2"><cell column="id">o-2</cell><cell column="qty">2</cell></row>'
        "</table>"
    ),
    "data-grid": (
        '<data-grid id="data-grid-sample" name="stock">'
        '<column key="name" label="Name" />'
        '<column key="qty" label="Qty" format="int" />'
        '<row id="data-grid-sample-row-1">'
        '<cell column="name">apple</cell><cell column="qty">3</cell></row>'
        "</data-grid>"
    ),
    "tabs": (
        '<tabs id="tabs-sample">'
        '<tab id="tab-sample-overview" label="Overview"><p>Overview content.</p></tab>'
        '<tab id="tab-sample-details" label="Details"><p>Details content.</p></tab>'
        "</tabs>"
    ),
    "tree-view": '<tree-view id="tree-view-sample" label="Workspace" />',
    "ul": ('<ul id="ul-sample"><li>First item</li><li>Second item</li></ul>'),
    "ol": ('<ol id="ol-sample" start="1"><li>First step</li><li>Second step</li></ol>'),
    "accordion": '<accordion id="accordion-sample" />',
    "dialog": '<dialog id="dialog-sample" title="Sample dialog"><p>Dialog body text.</p></dialog>',
    "modal": '<modal id="modal-sample" title="Sample modal"><p>Confirm the release to continue.</p></modal>',
    "command-palette": (
        '<vstack id="command-palette-sample-group">'
        '<command-palette id="command-palette-sample" onchange="sample.palette">'
        '<command-option value="deploy">Deploy workspace</command-option>'
        '<command-option value="sync">Sync extensions</command-option>'
        '<command-option value="clear">Clear logs</command-option>'
        "</command-palette>"
        '<p id="command-palette-sample-message">Select a command to run it.</p>'
        "</vstack>"
    ),
    "progress": f'<progress id="progress-sample" value="{_text("progress", "baseline")}" />',
    "spinner": '<spinner id="spinner-sample" />',
    "badge": '<badge id="badge-sample" onclick="sample.badge">New</badge>',
    "status": '<status id="status-sample" onclick="sample.status">✔ Ready</status>',
    "alert": '<alert id="alert-sample">Build passed</alert>',
    "toast": '<toast id="toast-sample" onclick="sample.toast">Saved</toast>',
    "notification": '<notification id="notification-sample">Sync complete</notification>',
    "log-viewer": (
        '<log-viewer id="log-viewer-sample">'
        "<line>[info] Engine started</line>"
        "<line>[info] Extensions loaded: 4</line>"
        "<line>[warn] Cache is cold</line>"
        "</log-viewer>"
    ),
    "sparkline": '<sparkline id="sparkline-sample" data="2,4,3,5,4,6" />',
    "button": (
        '<vstack id="button-sample-group">'
        '<button id="button-sample" class="component-playground-sample-button"'
        f' onclick="sample.button">{_text("button", "baseline")}</button>'
        f'<p id="button-sample-message">Press {_text("button", "baseline")} to show the message.</p>'
        "</vstack>"
    ),
}

GENERIC_VARIANT_SAMPLES: dict[str, str] = {
    "textarea": f'<textarea id="textarea-variant" name="notes">{_text("textarea", "variant")}</textarea>',
    "checkbox": (
        '<checkbox id="checkbox-variant" name="agree"'
        f"{_checked(GENERIC_USECASE_VALUES['checkbox']['variant'])}>"
        "I accept the terms (pre-checked)</checkbox>"
    ),
    "switch": (
        '<hstack id="switch-variant-row">'
        f'<switch id="switch-variant" name="notify"{_checked(GENERIC_USECASE_VALUES["switch"]["variant"])} />'
        '<p id="switch-variant-label">Notifications are on</p>'
        "</hstack>"
    ),
    "radio-group": (
        f'<radio-group id="radio-group-variant" name="tier">{_radio_options(_text("radio-group", "variant"))}'
        "</radio-group>"
    ),
    "dropdown": (
        '<dropdown id="dropdown-variant" name="team" prompt="Pick a team" '
        f'value="{_text("dropdown", "variant")}">'
        f"{_dropdown_options()}"
        "</dropdown>"
    ),
    "time-picker": (
        '<time-picker id="time-picker-variant" name="start_time" '
        f'value="{_text("time-picker", "variant")}" />'
    ),
    "calendar-picker": (
        '<calendar-picker id="calendar-picker-variant" name="day" '
        f'month="{_text("calendar-picker", "variant")[:7]}" value="{_text("calendar-picker", "variant")}" />'
    ),
    "table": (
        '<table id="table-variant">'
        '<column key="id" label="ID" sortable />'
        '<column key="qty" label="Qty" format="int" sortable />'
        '<row id="table-variant-row-1"><cell column="id">o-7</cell><cell column="qty">12</cell></row>'
        '<row id="table-variant-row-2"><cell column="id">o-8</cell><cell column="qty">4</cell></row>'
        '<row id="table-variant-row-3"><cell column="id">o-9</cell><cell column="qty">0</cell></row>'
        "</table>"
    ),
    "data-grid": (
        '<data-grid id="data-grid-variant" name="stock">'
        '<column key="name" label="Name" />'
        '<column key="qty" label="Qty" format="int" />'
        '<row id="data-grid-variant-row-1">'
        '<cell column="name">pear</cell><cell column="qty">7</cell></row>'
        '<row id="data-grid-variant-row-2">'
        '<cell column="name">plum</cell><cell column="qty">0</cell></row>'
        "</data-grid>"
    ),
    "tabs": (
        '<tabs id="tabs-variant">'
        '<tab id="tab-variant-risks" label="Risks"><p>Two risks are open.</p></tab>'
        '<tab id="tab-variant-owners" label="Owners"><p>Owner: release team.</p></tab>'
        '<tab id="tab-variant-history" label="History"><p>Released in 3 waves.</p></tab>'
        "</tabs>"
    ),
    "tree-view": (
        '<tree-view id="tree-view-variant" label="Extensions">'
        '<tree-item label="brave_tui" />'
        '<tree-item label="http-client" />'
        "</tree-view>"
    ),
    "ul": ('<ul id="ul-variant"><li>Canary release</li><li>Region rollout</li><li>Full release</li></ul>'),
    "ol": ('<ol id="ol-variant" start="4" type="a"><li>Approve plan</li><li>Deploy canary</li></ol>'),
    "accordion": (
        '<accordion id="accordion-variant">'
        '<accordion-item id="accordion-variant-item" title="Rollout plan" collapsed="false">'
        '<p id="accordion-variant-body">Phase 1: canary in one region.</p>'
        "</accordion-item>"
        "</accordion>"
    ),
    "dialog": (
        '<dialog id="dialog-variant" title="Confirm deletion">'
        "<p>Delete three items? This cannot be undone.</p>"
        "</dialog>"
    ),
    "modal": (
        '<modal id="modal-variant" title="Confirm release"><p>Release version 2.4 to all regions?</p></modal>'
    ),
    "command-palette": (
        '<vstack id="command-palette-variant-group">'
        '<command-palette id="command-palette-variant" onchange="sample.palette">'
        '<command-option value="rollback">Roll back release</command-option>'
        '<command-option value="pause">Pause rollout</command-option>'
        '<command-option value="notify">Notify on-call</command-option>'
        "</command-palette>"
        '<p id="command-palette-variant-message">Select a command to run it.</p>'
        "</vstack>"
    ),
    "progress": f'<progress id="progress-variant" total="100" value="{_text("progress", "variant")}" />',
    "spinner": (
        '<hstack id="spinner-variant-row">'
        '<spinner id="spinner-variant" />'
        '<p id="spinner-variant-label">Deploying release</p>'
        "</hstack>"
    ),
    "badge": '<badge id="badge-variant" onclick="sample.badge">Archived</badge>',
    "status": '<status id="status-variant" onclick="sample.status">✖ Failed</status>',
    "alert": '<alert id="alert-variant" severity="error">Build failed</alert>',
    "toast": '<toast id="toast-variant" severity="error" onclick="sample.toast">Save failed</toast>',
    "notification": (
        '<notification id="notification-variant" severity="warning">Sync delayed</notification>'
    ),
    "log-viewer": (
        '<log-viewer id="log-viewer-variant">'
        "<line>[error] Deploy failed in region eu-west</line>"
        "<line>[warn] Retrying in 30 seconds</line>"
        "<line>[info] Rollback started</line>"
        "</log-viewer>"
    ),
    "sparkline": '<sparkline id="sparkline-variant" data="3,5,2,8,6,9" />',
    "button": (
        '<vstack id="button-variant-group">'
        '<button id="button-variant" class="component-playground-sample-button"'
        f' onclick="sample.button" disabled>{_text("button", "variant")}</button>'
        '<p id="button-variant-message">Approve the change to enable this button.</p>'
        "</vstack>"
    ),
}

VARIANT_DIFFERENCES: dict[str, str] = {
    "textarea": "The field starts with text.",
    "checkbox": "The box starts checked.",
    "switch": "The switch starts on, with a label.",
    "radio-group": "Pro starts selected.",
    "dropdown": "Beta starts selected.",
    "time-picker": "Starts at 09:30.",
    "calendar-picker": "Shows December 2026. Starts on the 15th.",
    "table": "Sortable columns. Different rows.",
    "data-grid": "Editable grid with different rows.",
    "tabs": "Three tabs with different content.",
    "tree-view": "Two child items under the root.",
    "ul": "Three bullet items.",
    "ol": "Numbering starts at 4 and uses letters.",
    "accordion": "The item starts expanded.",
    "dialog": "Shows a delete confirmation.",
    "modal": "Shows a release confirmation.",
    "command-palette": "Three commands for rollout actions.",
    "progress": "Progress is at 92 percent.",
    "spinner": "Shows a spinner with a task label.",
    "badge": "Shows the Archived label.",
    "status": "Shows the Failed state.",
    "alert": "Uses the error severity.",
    "toast": "Uses the error severity.",
    "notification": "Uses the warning severity.",
    "log-viewer": "Shows error, warning, and info lines.",
    "sparkline": "Shows a different data series.",
    "button": "The button is disabled until the change is approved.",
}
