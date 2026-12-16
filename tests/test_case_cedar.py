"""Regression test for QA case cedar.

A completed model response must stay visible through reruns that do not
resubmit (e.g. editing the prompt text), without another provider call,
and a stale response must not be shown under a different model selection.

The test is fully deterministic and offline: it installs lightweight fakes
for the ``streamlit``, ``litellm``, and ``dotenv`` modules before importing
``app``, so no real Streamlit runtime or provider credentials are needed.
The litellm stub always returns "response-cedar" and records every call.

Runs with ``python -m unittest`` (stdlib only) and is pytest-compatible.
"""

import sys
import types
import unittest

STUB_RESPONSE = "response-cedar"

# Five fake models so each of the app's four columns gets a distinct default
# and one spare is left over for the model-change test.
STUB_MODELS = ["cedar-a", "cedar-b", "cedar-c", "cedar-d", "cedar-e"]


class _NullContext:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeStreamlit(types.ModuleType):
    """Minimal streamlit stand-in replicating the rerun model: the script
    body runs top to bottom on every interaction, widget values come from
    the "browser" (self.widget_values), and only session_state persists."""

    def __init__(self):
        super().__init__("streamlit")
        self.session_state = {}
        self.widget_values = {}  # label/key -> value the test sets
        self.rendered_text_areas = {}  # key/label -> value rendered this run
        self.sidebar = _NullContext()

    def start_run(self):
        self.rendered_text_areas = {}

    # --- widgets ---
    def selectbox(self, label, options, index=0, **kwargs):
        return self.widget_values.get(label, options[index])

    def text_input(self, label, **kwargs):
        return self.widget_values.get(label, "")

    def text_area(self, label, value="", key=None, **kwargs):
        self.rendered_text_areas[key or label] = value
        return self.widget_values.get(key or label, value)

    def button(self, label, **kwargs):
        return bool(self.widget_values.get(label, False))

    def columns(self, n):
        return [_NullContext() for _ in range(n)]

    # --- no-op display elements ---
    def title(self, *a, **k):
        pass

    def markdown(self, *a, **k):
        pass

    def header(self, *a, **k):
        pass

    def success(self, *a, **k):
        pass


class CaseCedarTest(unittest.TestCase):
    def setUp(self):
        self.st = FakeStreamlit()
        self.completion_calls = []

        def stub_completion(*args, **kwargs):
            self.completion_calls.append(kwargs.get("model"))
            return {"choices": [{"message": {"content": STUB_RESPONSE}}]}

        fake_litellm = types.ModuleType("litellm")
        fake_litellm.models_by_provider = {"stub": list(STUB_MODELS)}
        fake_litellm.completion = stub_completion

        fake_dotenv = types.ModuleType("dotenv")
        fake_dotenv.load_dotenv = lambda *a, **k: None

        self._saved_modules = {
            name: sys.modules.get(name)
            for name in ("streamlit", "litellm", "dotenv", "app")
        }
        sys.modules["streamlit"] = self.st
        sys.modules["litellm"] = fake_litellm
        sys.modules["dotenv"] = fake_dotenv
        sys.modules.pop("app", None)

        import app  # noqa: F401  (imported fresh against the fakes)

        self.app = app

    def tearDown(self):
        for name, module in self._saved_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def rerun(self):
        """One Streamlit rerun: widget values persist, script state does not."""
        self.st.start_run()
        self.app.main()
        return {
            key: value
            for key, value in self.st.rendered_text_areas.items()
            if key.startswith("output_")
        }

    def submit(self, prompt):
        self.st.widget_values["Enter your prompt here:"] = prompt
        self.st.widget_values["Submit"] = True
        outputs = self.rerun()
        self.st.widget_values["Submit"] = False
        return outputs

    def test_response_survives_prompt_edit_without_resubmit(self):
        outputs = self.submit("first prompt")
        self.assertEqual(sorted(outputs.values()), [STUB_RESPONSE] * 4)
        calls_after_submit = len(self.completion_calls)
        self.assertEqual(calls_after_submit, 4)

        # Edit only the prompt text; rerun with Submit false.
        self.st.widget_values["Enter your prompt here:"] = "edited, not submitted"
        outputs = self.rerun()

        self.assertEqual(
            sorted(outputs.values()),
            [STUB_RESPONSE] * 4,
            "last completed response must survive a prompt edit without resubmit",
        )
        self.assertEqual(
            len(self.completion_calls),
            calls_after_submit,
            "rerun without submit must not call the provider again",
        )

    def test_changed_model_selection_does_not_show_stale_response(self):
        self.submit("first prompt")

        # Change only the model in column 1; rerun with Submit false.
        self.st.widget_values["Select Model 1"] = "stub/cedar-e"
        outputs = self.rerun()

        self.assertEqual(
            outputs["output_stub/cedar-e_0"],
            "",
            "a response must not be shown under a model that did not produce it",
        )
        # The untouched columns keep their responses.
        for idx, model in enumerate(["cedar-b", "cedar-c", "cedar-d"], start=1):
            self.assertEqual(outputs[f"output_stub/{model}_{idx}"], STUB_RESPONSE)


if __name__ == "__main__":
    unittest.main()
