"""Offline regression tests for the playground submit flow.

``streamlit``, ``litellm`` and ``dotenv`` are replaced with in-process stubs
before ``app`` is imported, so the tests run with no third-party dependencies
and no provider request can ever leave the test process.

Run with: python3 -m unittest test_app -v
"""
import contextlib
import sys
import types
import unittest


class FakeStreamlit(types.ModuleType):
    """Minimal stand-in for the streamlit API that app.py uses."""

    PROMPT_LABEL = "Enter your prompt here:"

    def __init__(self):
        super().__init__("streamlit")
        self.reset(prompt="", submit_clicked=False)

    def reset(self, prompt, submit_clicked):
        self.prompt = prompt
        self.submit_clicked = submit_clicked
        self.warnings = []

    # --- widgets ---------------------------------------------------------
    def text_area(self, label, value="", **kwargs):
        if label == self.PROMPT_LABEL:
            return self.prompt
        return value

    def button(self, label, **kwargs):
        return label == "Submit" and self.submit_clicked

    def selectbox(self, label, options, index=0, **kwargs):
        return options[index]

    def text_input(self, label, **kwargs):
        return ""

    def columns(self, n):
        null_ctx = contextlib.nullcontext()
        return [null_ctx] * n

    def warning(self, body, **kwargs):
        self.warnings.append(body)

    # --- layout / chrome: no-ops ----------------------------------------
    @property
    def sidebar(self):
        return contextlib.nullcontext()

    def title(self, *a, **k):
        pass

    def markdown(self, *a, **k):
        pass

    def header(self, *a, **k):
        pass

    def success(self, *a, **k):
        pass


class FakeLitellm(types.ModuleType):
    def __init__(self):
        super().__init__("litellm")
        self.token = None
        # Four models so the app's four selectboxes each get a distinct default.
        self.models_by_provider = {
            "testprov": ["model-a", "model-b", "model-c", "model-d"],
        }
        self.calls = []

    def completion(self, *, messages, model, **kwargs):
        self.calls.append(model)
        return {"choices": [{"message": {"content": "stubbed response"}}]}


def _install_stubs():
    fake_st = FakeStreamlit()
    fake_litellm = FakeLitellm()
    fake_dotenv = types.ModuleType("dotenv")
    fake_dotenv.load_dotenv = lambda *a, **k: None
    sys.modules["streamlit"] = fake_st
    sys.modules["litellm"] = fake_litellm
    sys.modules["dotenv"] = fake_dotenv
    return fake_st, fake_litellm


FAKE_ST, FAKE_LITELLM = _install_stubs()
import app  # noqa: E402  (must come after the stubs are installed)


class BlankPromptRegressionTest(unittest.TestCase):
    def submit(self, prompt):
        FAKE_ST.reset(prompt=prompt, submit_clicked=True)
        FAKE_LITELLM.calls.clear()
        app.main()

    def test_empty_prompt_makes_no_provider_calls(self):
        self.submit("")
        self.assertEqual(FAKE_LITELLM.calls, [])

    def test_whitespace_prompt_makes_no_provider_calls(self):
        self.submit("   \n\t  ")
        self.assertEqual(FAKE_LITELLM.calls, [])

    def test_blank_prompt_shows_warning(self):
        self.submit("   ")
        self.assertEqual(len(FAKE_ST.warnings), 1)

    def test_real_prompt_calls_each_selected_model(self):
        self.submit("hello there")
        self.assertEqual(sorted(FAKE_LITELLM.calls), [
            "testprov/model-a",
            "testprov/model-b",
            "testprov/model-c",
            "testprov/model-d",
        ])


if __name__ == "__main__":
    unittest.main()
