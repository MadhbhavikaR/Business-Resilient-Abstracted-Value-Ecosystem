# BSML templates

This page explains the values and control tags that template files support.

## Template syntax

| Syntax | Meaning |
|---|---|
| `{{ name }}` | Inserts the value of `name`. |
| `{{ a.b }}` | Inserts a nested value. |
| `<if when="name">` | Includes the children when `name` is true. |
| `<for each="item in items">` | Repeats the children for each item. Inside the loop, use `item` and `item_index`. |

## Rules

1. Provide a value for every binding. A missing value raises `missing binding value for '<name>'`.
2. Pass a list to `<for each>`. Other types raise an error.
3. `<if when>` includes its children when the value is truthy.
4. A file read by `BsmlTemplateEngine.render_template` must use `<template>` as its root.

## Example

```html
<template>
  <h2>{{ profile.name }}</h2>
  <ul>
    <for each="item in items">
      <li>{{ item }}</li>
    </for>
  </ul>
</template>
```

## Related pages

- [BSML guide](./README.md)
- [Syntax and structure](./syntax.md)
- [TUI SDK reference](../architecture/tui-sdk-reference.md)
