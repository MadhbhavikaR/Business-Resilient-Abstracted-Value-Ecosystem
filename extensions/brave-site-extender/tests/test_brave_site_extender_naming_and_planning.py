"""Tests for the naming, sample, and planning rules of brave-site-extender."""

from __future__ import annotations

from brave_site_extender.brave_site_extender_operation_namer import OperationNamer
from brave_site_extender.brave_site_extender_operation_planner import OperationPlanner
from brave_site_extender.brave_site_extender_sample_body import SampleBody


def test_namer_builds_group_and_verb_from_method_and_path() -> None:
    namer = OperationNamer()
    assert namer.name("GET", "/api/orders") == "orders_list"
    assert namer.name("GET", "/api/orders/{id}") == "orders_get"
    assert namer.name("POST", "/api/orders") == "orders_create"
    assert namer.name("DELETE", "/api/orders/{id}") == "orders_delete"


def test_namer_names_path_placeholder_after_previous_segment() -> None:
    template, params = OperationNamer().path_template("/api/orders/{id}/items/{id}")
    assert template == "/api/orders/{order_id}/items/{item_id}"
    assert params == ("order_id", "item_id")


def test_sample_body_blanks_secrets_and_keeps_structure() -> None:
    sample = SampleBody().from_shape({"name": "string", "token": "redacted", "tags": ["string"]})
    assert sample == {"name": "", "token": "", "tags": [""]}


def test_planner_merges_duplicate_calls_and_skips_body_on_get() -> None:
    calls = [
        {
            "page": "/a",
            "method": "GET",
            "path": "/api/orders",
            "status": 200,
            "query_keys": ["page"],
            "request_shape": None,
            "response_shape": {"id": "number"},
        },
        {
            "page": "/b",
            "method": "GET",
            "path": "/api/orders",
            "status": 200,
            "query_keys": ["page", "sort"],
            "request_shape": None,
            "response_shape": None,
        },
    ]
    (op,) = OperationPlanner(OperationNamer(), SampleBody()).plan(calls)
    assert op.name == "orders_list"
    assert op.query_params == (("page", "page"), ("sort", "sort"))
    assert op.has_body is False
    assert op.pages == ("/a", "/b")
    assert op.statuses == (200,)


def test_planner_makes_query_argument_unique_against_path_param() -> None:
    calls = [
        {
            "page": "/a",
            "method": "GET",
            "path": "/{id}",
            "status": 200,
            "query_keys": ["id"],
            "request_shape": None,
            "response_shape": None,
        },
    ]
    (op,) = OperationPlanner(OperationNamer(), SampleBody()).plan(calls)
    assert op.path_params == ("id",)
    assert op.query_params == (("id_2", "id"),)
