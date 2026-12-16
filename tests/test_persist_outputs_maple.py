"""Regression test for QA case maple.

A completed model response must stay visible through unrelated reruns
(e.g. editing the prompt without submitting) and must not require another
provider call. A changed model selection must not show the old response.

Runs with no real provider access: ``streamlit``, ``litellm`` and ``dotenv``
are replaced with in-memory stubs before ``app`` is imported, and the stub
provider returns ``response-maple``.
"""

import contextlib
import os
import sys
import types

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeStreamlit(types.ModuleType):
    """Minimal stand-in for the streamlit API used by app.main().

    ``session_state`` persists across run() calls, mirroring how Streamlit
    keeps session state across reruns of the script.
    """

    def __init__(self):
        super().__init__("streamlit")
        self.session_state = {}
        self._reset_run_io()

    def _reset_run_io(self):
        self.prompt = ""
        self.submit = False
        self.displayed_outputs = {}

    # Configure the next simulated rerun.
    def start_run(self, prompt, submit):
        self._reset_run_io()
        self.prompt = prompt
        self.submit = submit

    # --- layout / display no-ops ---
    def title(self, *args, **kwargs):
        pass

    def markdown(self, *args, **kwargs):
        pass

    def header(self, *args, **kwargs):
        pass

    def success(self, *args, **kwargs):
        pass

    @property
    def sidebar(self):
        return contextlib.nullcontext()

    def columns(self, n):
        return [contextlib.nullcontext() for _ in range(n)]

    # --- widgets ---
    def selectbox(self, label, options, index=0, **kwargs):
        return options[index]

    def text_input(self, label, **kwargs):
        return ""

    def text_area(self, label, value="", key=None, **kwargs):
        if key is not None and str(key).startswith("output_"):
            self.displayed_outputs[key] = value
            return value
        return self.prompt

    def button(self, label, **kwargs):
        if label == "Submit":
            return self.submit
        return False


class FakeLiteLLM(types.ModuleType):
    """Stub provider: one deterministic model, counts completion calls."""

    def __init__(self):
        super().__init__("litellm")
        self.token = None
        self.models_by_provider = {"stub": ["maple-model", "maple-model-2",
                                            "maple-model-3", "maple-model-4"]}
        self.completion_calls = 0

    def completion(self, messages, model, **kwargs):
        self.completion_calls += 1
        return {"choices": [{"message": {"content": "response-maple"}}]}


def _install_stubs():
    fake_st = FakeStreamlit()
    fake_litellm = FakeLiteLLM()
    fake_dotenv = types.ModuleType("dotenv")
    fake_dotenv.load_dotenv = lambda *args, **kwargs: None

    sys.modules["streamlit"] = fake_st
    sys.modules["litellm"] = fake_litellm
    sys.modules["dotenv"] = fake_dotenv
    sys.modules.pop("app", None)
    if REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)
    import app
    return fake_st, fake_litellm, app


def test_response_survives_prompt_edit_without_resubmit():
    fake_st, fake_litellm, app = _install_stubs()

    # Rerun 1: submit the prompt; the stub provider answers.
    fake_st.start_run(prompt="hello", submit=True)
    app.main()
    assert fake_litellm.completion_calls == 4  # one per model column
    first_key = "output_stub/maple-model_0"
    assert fake_st.displayed_outputs[first_key] == "response-maple"

    # Rerun 2: only the prompt text changed, Submit is false.
    fake_st.start_run(prompt="hello edited", submit=False)
    app.main()
    assert fake_st.displayed_outputs[first_key] == "response-maple", (
        "completed response was erased by an unrelated rerun"
    )
    assert fake_litellm.completion_calls == 4, (
        "rerun without Submit must not call the provider again"
    )


def test_changed_model_selection_hides_old_response():
    fake_st, fake_litellm, app = _install_stubs()

    fake_st.start_run(prompt="hello", submit=True)
    app.main()
    assert fake_st.displayed_outputs["output_stub/maple-model_0"] == "response-maple"

    # Simulate a different model now being selected in column 0.
    fake_st.session_state["last_outputs"][0] = ("stub/other-model",
                                                "response-maple")
    fake_st.start_run(prompt="hello", submit=False)
    app.main()
    assert fake_st.displayed_outputs["output_stub/maple-model_0"] == "", (
        "a response from a different model must not be shown"
    )


if __name__ == "__main__":
    test_response_survives_prompt_edit_without_resubmit()
    test_changed_model_selection_hides_old_response()
    print("case maple regression tests passed")
