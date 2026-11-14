"""Tests for the brave serve command builder."""

from brave.serve_command import ServeCommand


def test_split_args_separates_serve_options_from_brave_args():
    serve, brave = ServeCommand._split_args(["--port", "9000", "--", "extension", "list"])
    assert serve == ["--port", "9000"]
    assert brave == ["extension", "list"]


def test_split_args_without_separator_keeps_all_as_serve_options():
    serve, brave = ServeCommand._split_args(["--dev"])
    assert serve == ["--dev"]
    assert brave == []


def test_brave_command_runs_module_with_passthrough_args():
    command = ServeCommand._brave_command(["extension", "list"])
    assert "-m brave.run extension list" in command
