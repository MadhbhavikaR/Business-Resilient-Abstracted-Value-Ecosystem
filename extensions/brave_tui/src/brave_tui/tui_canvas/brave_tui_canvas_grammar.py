"""Lark grammar for one Mermaid flowchart statement line."""

from __future__ import annotations

STATEMENT_GRAMMAR = r"""
start: node_ref (edge node_ref)*

node_ref: NODE_ID shape? cls?

shape: rect | round_shape | stadium | database | diamond | hexagon
rect: "[" label "]"
round_shape: "(" label ")"
stadium: "([" label "])"
database: "[(" label ")]"
diamond: "{" label "}"
hexagon: "{{" label "}}"

cls: ":::" CLASS_NAME

edge: EDGE_OP edge_label?
edge_label: "|" label "|"

label: QUOTED | LABEL_TEXT

NODE_ID: /[A-Za-z_][A-Za-z0-9_]*/
CLASS_NAME: /[A-Za-z_][A-Za-z0-9_\-]*/
EDGE_OP: /-\.->|-\.-|-->|---|==>|===/
QUOTED: /"[^"\n]*"/
LABEL_TEXT: /[^\[\](){}"|\n]+/

%ignore /[ \t]+/
"""
