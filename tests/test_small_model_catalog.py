"""Regression tests: the sidebar must not crash when the model catalog is small.

The app used to render a fixed 4 model dropdowns with default index 0-3, so a
catalog with fewer than 4 models raised StreamlitAPIException ("Selectbox index
must be ... less than the length of options"). These tests stub litellm so no
provider is ever contacted.
"""
import pathlib
import sys
import types

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")


def _stub_litellm(models_by_provider):
    """Install a fake litellm module so app.py never touches real providers."""
    stub = types.ModuleType("litellm")
    stub.models_by_provider = models_by_provider

    def completion(*args, **kwargs):
        raise AssertionError("completion() must not be called from these tests")

    stub.completion = completion
    sys.modules["litellm"] = stub
    return stub


@pytest.fixture(autouse=True)
def restore_litellm():
    original = sys.modules.get("litellm")
    yield
    if original is not None:
        sys.modules["litellm"] = original
    else:
        sys.modules.pop("litellm", None)


def run_app_with_catalog(models_by_provider):
    _stub_litellm(models_by_provider)
    at = AppTest.from_file(APP_PATH)
    at.run()
    return at


def test_sidebar_with_two_models_does_not_crash():
    at = run_app_with_catalog({"anthropic": ["claude-a", "claude-b"]})
    assert not at.exception, f"app raised: {[e.value for e in at.exception]}"
    # One dropdown per available model, each defaulting to a distinct model.
    assert len(at.selectbox) == 2
    assert [sb.value for sb in at.selectbox] == [
        "anthropic/claude-a",
        "anthropic/claude-b",
    ]


def test_sidebar_with_one_model_does_not_crash():
    at = run_app_with_catalog({"anthropic": ["claude-a"]})
    assert not at.exception, f"app raised: {[e.value for e in at.exception]}"
    assert len(at.selectbox) == 1
    assert at.selectbox[0].value == "anthropic/claude-a"


def test_sidebar_with_empty_catalog_does_not_crash():
    at = run_app_with_catalog({})
    assert not at.exception, f"app raised: {[e.value for e in at.exception]}"
    assert len(at.selectbox) == 0
    assert len(at.warning) == 1


def test_sidebar_with_large_catalog_keeps_four_slots():
    at = run_app_with_catalog({"anthropic": [f"claude-{i}" for i in range(10)]})
    assert not at.exception, f"app raised: {[e.value for e in at.exception]}"
    assert len(at.selectbox) == 4
    assert len({sb.value for sb in at.selectbox}) == 4


def test_get_default_model_indexes():
    _stub_litellm({})
    sys.path.insert(0, str(pathlib.Path(APP_PATH).parent))
    try:
        sys.modules.pop("app", None)
        import app
    finally:
        sys.path.pop(0)

    assert app.get_default_model_indexes(0) == []
    assert app.get_default_model_indexes(2) == [0, 1]
    assert app.get_default_model_indexes(4) == [0, 1, 2, 3]
    assert app.get_default_model_indexes(10) == [0, 1, 2, 3]
