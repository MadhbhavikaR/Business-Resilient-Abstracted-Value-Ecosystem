"""BSML samples for the generic component pages in the playground.

GENERIC_COMPONENT_SAMPLES holds the baseline for each component.
GENERIC_VARIANT_SAMPLES holds a variant that changes state, values, options, or
severity. Each value must parse through BsmlWidget, so every page renders live.
Ids follow the `<component>-sample` and `<component>-variant` patterns used by
the page styles.
"""

GENERIC_COMPONENT_SAMPLES: dict[str, str] = {
    "textarea": '<textarea id="textarea-sample" name="notes" />',
    "checkbox": '<checkbox id="checkbox-sample" name="agree">I accept the terms</checkbox>',
    "switch": (
        '<hstack id="switch-sample-row">'
        '<switch id="switch-sample" name="notify" />'
        '<p id="switch-sample-label">Send notifications</p>'
        "</hstack>"
    ),
    "radio-group": (
        '<radio-group id="radio-group-sample" name="tier">'
        '<radio value="free" checked>Free</radio>'
        '<radio value="pro">Pro</radio>'
        "</radio-group>"
    ),
    "dropdown": (
        '<dropdown id="dropdown-sample" name="team" prompt="Pick a team">'
        '<dropdown-option value="alpha">Alpha</dropdown-option>'
        '<dropdown-option value="beta">Beta</dropdown-option>'
        "</dropdown>"
    ),
    "time-picker": '<time-picker id="time-picker-sample" name="start_time" />',
    "calendar-picker": '<calendar-picker id="calendar-picker-sample" name="day" />',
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
    "dialog": '<dialog id="dialog-sample" title="Sample dialog" />',
    "modal": '<modal id="modal-sample" title="Sample modal" />',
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
    "progress": '<progress id="progress-sample" value="40" />',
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
    "sparkline": '<sparkline id="sparkline-sample" />',
    "button": (
        '<vstack id="button-sample-group">'
        '<button id="button-sample" onclick="sample.button">Run</button>'
        '<p id="button-sample-message">Press Run to show the message.</p>'
        "</vstack>"
    ),
}

GENERIC_VARIANT_SAMPLES: dict[str, str] = {
    "textarea": (
        '<textarea id="textarea-variant" name="notes">'
        "Phase 1: canary in one region.\nPhase 2: all regions."
        "</textarea>"
    ),
    "checkbox": (
        '<checkbox id="checkbox-variant" name="agree" checked>I accept the terms (pre-checked)</checkbox>'
    ),
    "switch": (
        '<hstack id="switch-variant-row">'
        '<switch id="switch-variant" name="notify" checked />'
        '<p id="switch-variant-label">Notifications are on</p>'
        "</hstack>"
    ),
    "radio-group": (
        '<radio-group id="radio-group-variant" name="tier">'
        '<radio value="free">Free</radio>'
        '<radio value="pro" checked>Pro</radio>'
        '<radio value="team">Team</radio>'
        "</radio-group>"
    ),
    "dropdown": (
        '<dropdown id="dropdown-variant" name="team" prompt="Pick a team" value="beta">'
        '<dropdown-option value="alpha">Alpha</dropdown-option>'
        '<dropdown-option value="beta">Beta</dropdown-option>'
        '<dropdown-option value="gamma">Gamma</dropdown-option>'
        "</dropdown>"
    ),
    "time-picker": (
        '<time-picker id="time-picker-variant" name="start_time" value="09:30" min="08:00" max="18:00" />'
    ),
    "calendar-picker": (
        '<calendar-picker id="calendar-picker-variant" name="day" month="2026-12" value="2026-12-15" />'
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
    "progress": '<progress id="progress-variant" total="100" value="92" />',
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
        '<button id="button-variant" onclick="sample.button" disabled>Confirm rollout</button>'
        '<p id="button-variant-message">Approve the change to enable this button.</p>'
        "</vstack>"
    ),
}
