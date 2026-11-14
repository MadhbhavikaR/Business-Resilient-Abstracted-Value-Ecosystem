# Textual CSS Types: Agent-Ready Reference

> A compact reference for generating and reviewing Textual TCSS and Python style assignments. It covers the requested CSS value types and links each type to its canonical documentation page.

## Agent operating instructions

1. Treat angle-bracket names such as `<color>` and `<scalar>` as grammar types, not literal TCSS text.
2. Select a concrete value accepted by the style property. Example: write `color: #7dd3fc;`, not `color: <color>;`.
3. Check the target style's formal syntax because one declaration may combine several types, such as `border: <border> <color>;`.
4. Prefer TCSS for stable presentation and `widget.styles.<property>` for runtime changes.
5. Keep units on `<scalar>` values unless the target property explicitly accepts a bare cell count.
6. In Python, use the style property's native assignment form. Strings generally mirror TCSS, while compound properties may use tuples.
7. Validate version-sensitive values against the linked Textual documentation when the project version differs from the one used to prepare this reference.

## Minimal TCSS and Python pattern

```css
#panel {
    width: 60%;
    min-height: 8;
    border: round $accent;
    background: #101827;
    color: rgb(226, 232, 240);
    overflow-y: auto;
    text-align: center;
}
```

```python
panel = self.query_one("#panel")
panel.styles.width = "60%"
panel.styles.min_height = 8
panel.styles.border = ("round", "$accent")
panel.styles.background = "#101827"
panel.styles.color = "rgb(226, 232, 240)"
panel.styles.overflow_y = "auto"
panel.styles.text_align = "center"
```

## Quick selection guide

| Need | CSS type | Representative values |
|---|---|---|
| Border line shape | `<border>` | `solid`, `round`, `heavy`, `double` |
| Foreground/background/border color | `<color>` | `red`, `#ff0000`, `rgb(...)`, `$accent` |
| Patterned fill | `<hatch>` | `left`, `right`, `cross`, `horizontal`, `vertical` |
| Horizontal alignment | `<horizontal>` | `left`, `center`, `right` |
| Whole number | `<integer>` | `0`, `3`, `-2` where negatives are permitted |
| Keyline weight | `<keyline>` | `none`, `thin`, `heavy`, `double` |
| Identifier | `<name>` | `sidebar`, `result-row`, `panel_2` |
| Integer or decimal | `<number>` | `3`, `0.5`, `1.25` |
| Overflow behavior | `<overflow>` | `hidden`, `scroll`, `auto` |
| Mouse pointer | `<pointer>` | `default`, `pointer`, `text`, `wait` |
| Layout positioning model | `<position>` | `relative`, `absolute` |
| Percentage | `<percentage>` | `0%`, `50%`, `100%` |
| Dimension/offset value | `<scalar>` | `12`, `50%`, `1fr`, `20vw`, `auto` |
| Text alignment | `<text-align>` | `start`, `end`, `left`, `right`, `center`, `justify` |
| Text emphasis flags | `<text-style>` | `bold`, `italic`, `underline`, `reverse`, `none` |
| Vertical alignment | `<vertical>` | `top`, `middle`, `bottom` |

## Type index

- [`<border>`](#border)
- [`<color>`](#color)
- [`<hatch>`](#hatch)
- [`<horizontal>`](#horizontal)
- [`<integer>`](#integer)
- [`<keyline>`](#keyline)
- [`<name>`](#name)
- [`<number>`](#number)
- [`<overflow>`](#overflow)
- [`<pointer>`](#pointer)
- [`<position>`](#position)
- [`<percentage>`](#percentage)
- [`<scalar>`](#scalar)
- [`<text-align>`](#text-align)
- [`<text-style>`](#text-style)
- [`<vertical>`](#vertical)

## Type reference

### `<border>`

- **Purpose:** Selects the character-cell border shape. A border declaration normally combines this type with `<color>`.
- **Documentation:** [Textual `<border>` documentation](https://textual.textualize.io/css_types/border/)
- **Current named values:** `ascii`, `blank`, `block`, `dashed`, `double`, `heavy`, `hidden`, `hkey`, `inner`, `none`, `outer`, `panel`, `round`, `solid`, `tab`, `tall`, `thick`, `vkey`, `wide`.
- **Important behavior:** `blank` reserves border space without drawing a visible line; `hidden` aliases `none`; direction-specific properties include `border-top`, `border-right`, `border-bottom`, and `border-left`.

```css
#panel {
    border: round $accent;
    border-bottom: heavy #38bdf8;
}
```

```python
panel.styles.border = ("round", "$accent")
panel.styles.border_bottom = ("heavy", "#38bdf8")
```

**Agent rule:** Do not confuse border style with thickness measured in cells. Textual borders are selected from named terminal-rendering styles.

### `<color>`

- **Purpose:** Specifies foreground, background, border, outline, scrollbar, hatch, and other colors.
- **Documentation:** [Textual `<color>` documentation](https://textual.textualize.io/css_types/color/)
- **Accepted forms:** named colors, hexadecimal RGB/RGBA, `rgb(...)`, `rgba(...)`, `hsl(...)`, `hsla(...)`, and Textual theme variables such as `$primary`, `$accent`, `$text`, and `$surface`.
- **Alpha:** Use an alpha channel where supported, such as `rgba(2, 6, 23, 0.75)` or an 8-digit hex color.

```css
.notice {
    color: white;
    background: rgba(15, 23, 42, 0.92);
    border: solid $warning;
}
```

```python
notice.styles.color = "white"
notice.styles.background = "rgba(15, 23, 42, 0.92)"
```

**Agent rule:** Prefer theme variables for colors that must follow Textual's active theme. Use literal colors only when the design requires a fixed value.

### `<hatch>`

- **Purpose:** Defines a repeated character pattern and color for the `hatch` style.
- **Documentation:** [Textual `<hatch>` documentation](https://textual.textualize.io/css_types/hatch/)
- **Named patterns:** `left` (`╲`), `right` (`╱`), `cross` (`╳`), `horizontal` (`─`), `vertical` (`│`). A single quoted character can also be used where supported.
- **Typical syntax:** a hatch pattern or character followed by a color; alpha may be supplied as a percentage.

```css
.disabled-area {
    hatch: cross rgba(148, 163, 184, 0.35);
}
```

```python
widget.styles.hatch = ("cross", "rgba(148, 163, 184, 0.35)")
```

**Agent rule:** Use hatch for overlays and unavailable regions, not for primary body text where repeated characters reduce readability.

### `<horizontal>`

- **Purpose:** Represents alignment along the horizontal axis.
- **Documentation:** [Textual `<horizontal>` documentation](https://textual.textualize.io/css_types/horizontal/)
- **Values:** `left`, `center`, `right`.
- **Common styles:** `align-horizontal` and the horizontal component of `align`.

```css
.dialog-host {
    align-horizontal: center;
}
```

```python
widget.styles.align_horizontal = "center"
```

**Agent rule:** This aligns child layout within a container. It does not align text inside a widget; use `<text-align>` for text.

### `<integer>`

- **Purpose:** Represents a whole number with no decimal part.
- **Documentation:** [Textual `<integer>` documentation](https://textual.textualize.io/css_types/integer/)
- **Syntax:** optional sign followed by digits, for example `0`, `4`, or `-1` when the consuming property permits negative values.
- **Common uses:** grid counts, spans, transition repeat-like counts, and property-specific numeric settings.

```css
.results {
    grid-size: 3 2;
}
```

```python
widget.styles.grid_size = (3, 2)
```

**Agent rule:** A syntactically valid negative integer may still be rejected by a property that requires a non-negative value.

### `<keyline>`

- **Purpose:** Selects a keyline style used by styles that draw guide or focus keylines.
- **Documentation:** [Textual `<keyline>` documentation](https://textual.textualize.io/css_types/keyline/)
- **Values:** `none`, `thin`, `heavy`, `double`.

```css
.focus-region {
    keyline: heavy $accent;
}
```

```python
widget.styles.keyline = ("heavy", "$accent")
```

**Agent rule:** A keyline is a lightweight visual guide. Use `<border>` when the widget requires a full box boundary that participates in border rendering.

### `<name>`

- **Purpose:** Represents an identifier-like name in TCSS grammar.
- **Documentation:** [Textual `<name>` documentation](https://textual.textualize.io/css_types/name/)
- **Typical shape:** starts with a letter or underscore and continues with letters, digits, hyphens, or underscores.
- **Common uses:** named areas, animation identifiers, layout-related names, and property-specific symbolic values.

```css
/* "sidebar" is a name used by the consuming declaration. */
#navigation {
    layer: sidebar;
}
```

**Agent rule:** If the value contains spaces or punctuation outside identifier syntax, check whether the property expects a quoted string instead of `<name>`.

### `<number>`

- **Purpose:** Represents either an integer or a real number with a decimal part.
- **Documentation:** [Textual `<number>` documentation](https://textual.textualize.io/css_types/number/)
- **Examples:** `3`, `0.5`, `1.25`.
- **Python mapping:** generally `int` or `float`.

```css
.translucent {
    opacity: 0.85;
}
```

```python
widget.styles.opacity = 0.85
```

**Agent rule:** Do not append `%` when the property expects `<number>`. `85%` is a `<percentage>`, not the number `0.85`.

### `<overflow>`

- **Purpose:** Controls what happens when content is larger than a widget's content region.
- **Documentation:** [Textual `<overflow>` documentation](https://textual.textualize.io/css_types/overflow/)
- **Values:** `hidden`, `scroll`, `auto`.
- **Meaning:** `hidden` clips overflow; `scroll` enables scrolling; `auto` enables scrolling when required.
- **Common styles:** `overflow`, `overflow-x`, and `overflow-y`.

```css
.log-pane {
    overflow-x: hidden;
    overflow-y: auto;
}
```

```python
widget.styles.overflow_x = "hidden"
widget.styles.overflow_y = "auto"
```

**Agent rule:** Prefer `auto` for conditional scrolling. Use `hidden` intentionally because clipped content becomes inaccessible unless another interaction exposes it.

### `<pointer>`

- **Purpose:** Selects the mouse pointer shown when hovering over a widget in environments that support pointer shapes.
- **Documentation:** [Textual `<pointer>` documentation](https://textual.textualize.io/css_types/pointer/)
- **Common values:** `default`, `pointer`, `text`, `wait`, `progress`, `help`, `move`, `grab`, `grabbing`, `not-allowed`, `crosshair`, `zoom-in`, `zoom-out`.
- **Resize values:** `n-resize`, `ne-resize`, `e-resize`, `se-resize`, `s-resize`, `sw-resize`, `w-resize`, `nw-resize`, `ns-resize`, `ew-resize`, `nesw-resize`, `nwse-resize`.
- **Additional values:** `alias`, `cell`, `copy`, `no-drop`, `vertical-text`.

```css
Button {
    pointer: pointer;
}
Button:disabled {
    pointer: not-allowed;
}
```

```python
button.styles.pointer = "pointer"
```

**Agent rule:** Pointer appearance is a secondary cue. Preserve keyboard focus, bindings, and disabled state semantics.

### `<position>`

- **Purpose:** Selects whether a widget participates in normal layout positioning or is positioned independently.
- **Documentation:** [Textual `<position>` documentation](https://textual.textualize.io/css_types/position/)
- **Values:** `relative`, `absolute`.
- **Meaning:** `relative` remains associated with normal layout; `absolute` allows positioning outside normal flow using offset/location styles.

```css
.badge {
    position: absolute;
    offset: 2 1;
}
```

```python
badge.styles.position = "absolute"
badge.styles.offset = (2, 1)
```

**Agent rule:** Use absolute positioning sparingly. It can overlap siblings and behave poorly when terminal dimensions change.

### `<percentage>`

- **Purpose:** Represents a numeric proportion followed by `%`.
- **Documentation:** [Textual `<percentage>` documentation](https://textual.textualize.io/css_types/percentage/)
- **Examples:** `0%`, `25%`, `50%`, `100%`.
- **Context:** Interpretation depends on the consuming style, often relative to an available width, height, or another computed value.

```css
.sidebar {
    width: 30%;
}
.content {
    width: 70%;
}
```

```python
sidebar.styles.width = "30%"
```

**Agent rule:** A percentage is not always relative to the screen. Check the style's definition to identify the containing or reference dimension.

### `<scalar>`

- **Purpose:** Represents a size, coordinate, offset, or flexible layout amount.
- **Documentation:** [Textual `<scalar>` documentation](https://textual.textualize.io/css_types/scalar/)
- **Common forms:** bare cell counts such as `12`; percentages such as `50%`; viewport units `vw` and `vh`; widget-relative units `w` and `h`; fractions such as `1fr`; and `auto` where the property permits it.
- **Common uses:** `width`, `height`, `min-width`, `max-width`, `offset`, grid track sizes, and spacing-related properties that accept scalar grammar.

```css
#sidebar {
    width: 28;
    min-width: 20;
    max-width: 40%;
}
#main {
    width: 1fr;
    height: 100%;
}
```

```python
sidebar.styles.width = 28
sidebar.styles.max_width = "40%"
main.styles.width = "1fr"
```

**Agent rule:** Use `fr` for sharing remaining space, `%` for proportional container sizing, `vw`/`vh` for viewport-relative sizing, and bare integers for fixed terminal cells. Avoid fixed dimensions when content or localization can grow.

### `<text-align>`

- **Purpose:** Aligns text content within its available line width.
- **Documentation:** [Textual `<text-align>` documentation](https://textual.textualize.io/css_types/text_align/)
- **Values:** `start`, `end`, `left`, `right`, `center`, `justify`.
- **Directional behavior:** `start` and `end` are preferable when writing direction may vary; `left` and `right` are physical directions.

```css
.title {
    text-align: center;
}
.body-copy {
    text-align: start;
}
```

```python
widget.styles.text_align = "center"
```

**Agent rule:** This affects text rendering, not child-widget placement. Use `<horizontal>` through `align-horizontal` to position children.

### `<text-style>`

- **Purpose:** Applies one or more terminal text emphasis flags.
- **Documentation:** [Textual `<text-style>` documentation](https://textual.textualize.io/css_types/text_style/)
- **Canonical flags:** `bold`, `dim`, `italic`, `underline`, `reverse`, `strike`, `overline`, `blink`, `none`.
- **Accepted aliases in current Textual:** `b`, `i`, `u`, `o`, and `uu`; `not` may be used by style parsing to negate a following flag in supported contexts.
- **Combination:** Multiple flags may be space-separated.

```css
.heading {
    text-style: bold underline;
}
.muted {
    text-style: dim;
}
```

```python
heading.styles.text_style = "bold underline"
```

**Agent rule:** Prefer canonical full words in generated TCSS. Terminal support for effects such as `blink`, `overline`, or double underline can vary.

### `<vertical>`

- **Purpose:** Represents alignment along the vertical axis.
- **Documentation:** [Textual `<vertical>` documentation](https://textual.textualize.io/css_types/vertical/)
- **Values:** `top`, `middle`, `bottom`.
- **Common styles:** `align-vertical` and the vertical component of `align`.

```css
.dialog-host {
    align-vertical: middle;
}
```

```python
widget.styles.align_vertical = "middle"
```

**Agent rule:** This aligns child layout within the container's available height. It does not change text baseline or line spacing.

## Compound style recipes

### Center a dialog

```css
Screen {
    align: center middle;
}
#dialog {
    width: 70;
    max-width: 90%;
    height: auto;
    border: round $accent;
    background: $surface;
}
```

### Scrollable content panel

```css
#content {
    width: 1fr;
    height: 100%;
    overflow-x: hidden;
    overflow-y: auto;
    border-left: solid $primary;
}
```

### Absolute status badge

```css
#card {
    position: relative;
}
#badge {
    position: absolute;
    offset: 2 1;
    color: $text;
    background: $success;
    text-style: bold;
    pointer: help;
}
```

## Frequent agent mistakes

| Mistake | Incorrect | Correct approach |
|---|---|---|
| Writing grammar literally | `width: <scalar>;` | `width: 40%;` |
| Mixing child and text alignment | `text-align: center` to center a `Button` child | `align-horizontal: center` on the parent |
| Omitting border color | `border: round;` | `border: round $accent;` |
| Confusing number and percentage | `opacity: 85%;` | `opacity: 0.85;` |
| Forcing scrollbars unnecessarily | `overflow-y: scroll;` everywhere | Prefer `overflow-y: auto;` |
| Using absolute positioning for normal layout | Every child has `position: absolute` | Use vertical, horizontal, or grid layout |
| Assuming pointer support replaces semantics | Only `pointer: not-allowed` | Also disable the widget and preserve focus behavior |
| Using physical text direction unnecessarily | `text-align: left` | Prefer `text-align: start` for direction-aware content |

## Validation checklist

- Every declaration uses a concrete value rather than an angle-bracket grammar token.
- Compound declarations include all required components, such as border style plus color.
- `<number>` and `<percentage>` are not interchanged.
- `<horizontal>`/`<vertical>` are used for child alignment; `<text-align>` is used for rendered text.
- Scalar units reflect intent: cells for fixed terminal size, `%` for proportional sizing, `fr` for remaining-space allocation, and `vw`/`vh` for viewport-relative sizing.
- Overflow does not accidentally hide interactive or important content.
- Absolute-positioned widgets have been checked at small terminal sizes.
- Theme variables are preferred when the color should adapt to the active Textual theme.
- Python style property names use underscores, for example `align_horizontal`, `overflow_y`, and `text_align`.
- Values are checked against the project's installed Textual version when using newly added border or pointer values.

## Source and version note

The canonical documentation links follow Textual's `css_types` reference structure. The enumerated values were cross-checked against the installed Textual 8.2.8 CSS constants, while the linked online documentation may describe a newer release. The consuming style's own formal syntax remains authoritative because not every style accepts every otherwise valid value of a general CSS type.
