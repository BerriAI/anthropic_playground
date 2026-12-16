"""Regression tests for the sidebar "Set API Keys" flow.

Users reported entering a provider key in the sidebar, clicking
"Set API Keys", seeing a success message, and still getting
authentication errors: the key was only written to the environment
when the variable already existed, so for anyone without a .env the
click silently did nothing.

The tests drive the app's real main() through a scripted fake
streamlit module, so they exercise the actual user flow (type a key,
click the button) without streamlit, litellm, real keys, or provider
calls. Run them with:

    python -m unittest discover tests
"""

import contextlib
import importlib.util
import os
import sys
import types
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PATH = os.path.join(REPO_ROOT, "app.py")

FAKE_PROVIDERS = {
    "openai": ["gpt-fake"],
    "anthropic": ["claude-fake"],
    "cohere": ["command-fake"],
    "replicate": ["llama-fake"],
}


class FakeStreamlit(types.ModuleType):
    """Minimal scripted stand-in for the streamlit API used by app.py."""

    def __init__(self, text_inputs=None, buttons=None, selectboxes=None):
        super().__init__("streamlit")
        self.scripted_text_inputs = text_inputs or {}
        self.scripted_buttons = buttons or {}
        self.scripted_selectboxes = selectboxes or {}
        self.success_messages = []
        self.warning_messages = []
        self.sidebar = contextlib.nullcontext()

    # --- widgets -----------------------------------------------------
    def selectbox(self, label, options, index=0, **kwargs):
        if label in self.scripted_selectboxes:
            return self.scripted_selectboxes[label]
        return options[index]

    def text_input(self, label, **kwargs):
        # Duplicate-provider slots share a label, so entries may also be
        # scripted by the widget's `key` (the slot index in app.py).
        widget_key = kwargs.get("key")
        if widget_key in self.scripted_text_inputs:
            return self.scripted_text_inputs[widget_key]
        return self.scripted_text_inputs.get(label, "")

    def button(self, label, **kwargs):
        return self.scripted_buttons.get(label, False)

    def text_area(self, label=None, **kwargs):
        return self.scripted_text_inputs.get(label, "")

    def columns(self, n, **kwargs):
        return [contextlib.nullcontext() for _ in range(n)]

    # --- feedback ----------------------------------------------------
    def success(self, message, **kwargs):
        self.success_messages.append(message)

    def warning(self, message, **kwargs):
        self.warning_messages.append(message)

    # --- no-op chrome ------------------------------------------------
    def title(self, *args, **kwargs):
        pass

    def markdown(self, *args, **kwargs):
        pass

    def header(self, *args, **kwargs):
        pass


def load_app(fake_st):
    """Import app.py with fake streamlit/litellm/dotenv modules."""
    fake_litellm = types.ModuleType("litellm")
    fake_litellm.models_by_provider = dict(FAKE_PROVIDERS)
    fake_litellm.completion = lambda **kwargs: (_ for _ in ()).throw(
        AssertionError("completion() must not be called by these tests")
    )
    fake_dotenv = types.ModuleType("dotenv")
    fake_dotenv.load_dotenv = lambda *args, **kwargs: None

    saved = {
        name: sys.modules.get(name) for name in ("streamlit", "litellm", "dotenv", "app")
    }
    sys.modules["streamlit"] = fake_st
    sys.modules["litellm"] = fake_litellm
    sys.modules["dotenv"] = fake_dotenv
    try:
        spec = importlib.util.spec_from_file_location("app", APP_PATH)
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        return app
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def run_set_keys_flow(text_inputs):
    """Render the app once with the given sidebar entries and click
    "Set API Keys". Returns the fake streamlit for assertions."""
    fake_st = FakeStreamlit(
        text_inputs=text_inputs, buttons={"Set API Keys": True}
    )
    app = load_app(fake_st)
    app.main()
    return fake_st


class EnvIsolationMixin(unittest.TestCase):
    KEY_NAMES = [f"{provider.upper()}_API_KEY" for provider in FAKE_PROVIDERS]

    def setUp(self):
        self._saved_env = {name: os.environ.get(name) for name in self.KEY_NAMES}
        for name in self.KEY_NAMES:
            os.environ.pop(name, None)

    def tearDown(self):
        for name, value in self._saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


class TestSetApiKeysFlow(EnvIsolationMixin):
    def test_entered_key_is_set_when_env_var_absent(self):
        """The reported bug: with no pre-existing env var, the key the
        user typed must end up in the environment."""
        fake_st = run_set_keys_flow(
            {"Enter your OPENAI_API_KEY": "sk-test-entered-in-sidebar"}
        )

        self.assertEqual(
            os.environ.get("OPENAI_API_KEY"), "sk-test-entered-in-sidebar"
        )
        self.assertEqual(len(fake_st.success_messages), 1)
        self.assertIn("OPENAI_API_KEY", fake_st.success_messages[0])

    def test_blank_input_does_not_overwrite_existing_key(self):
        os.environ["ANTHROPIC_API_KEY"] = "sk-from-dotenv"

        run_set_keys_flow({"Enter your OPENAI_API_KEY": "sk-new-openai"})

        self.assertEqual(os.environ.get("ANTHROPIC_API_KEY"), "sk-from-dotenv")

    def test_no_input_shows_warning_not_success(self):
        fake_st = run_set_keys_flow({})

        self.assertEqual(fake_st.success_messages, [])
        self.assertEqual(len(fake_st.warning_messages), 1)
        for name in self.KEY_NAMES:
            self.assertIsNone(os.environ.get(name))


class TestDuplicateProviderSlots(EnvIsolationMixin):
    """Two selected model slots can belong to the same provider; the
    later slot's blank key field must not discard what the user typed
    in the earlier slot before clicking "Set API Keys"."""

    # Slot 3 (default: cohere) is scripted to pick the same openai
    # model as slot 1, so both slots render an OPENAI_API_KEY field.
    DUPLICATE_SLOT = {"Select Model 3": "openai/gpt-fake"}

    def run_duplicate_flow(self, text_inputs):
        fake_st = FakeStreamlit(
            text_inputs=text_inputs,
            buttons={"Set API Keys": True},
            selectboxes=self.DUPLICATE_SLOT,
        )
        app = load_app(fake_st)
        app.main()
        return fake_st

    def test_blank_later_slot_keeps_key_from_earlier_slot(self):
        """The regression: a key typed in slot 1 must survive slot 3's
        blank field for the same provider."""
        fake_st = self.run_duplicate_flow({0: "sk-typed-in-first-slot"})

        self.assertEqual(
            os.environ.get("OPENAI_API_KEY"), "sk-typed-in-first-slot"
        )
        self.assertEqual(len(fake_st.success_messages), 1)
        self.assertIn("OPENAI_API_KEY", fake_st.success_messages[0])

    def test_nonblank_later_slot_still_overrides_earlier_slot(self):
        self.run_duplicate_flow({0: "sk-first", 2: "sk-second"})

        self.assertEqual(os.environ.get("OPENAI_API_KEY"), "sk-second")

    def test_key_entered_only_in_later_duplicate_slot_is_set(self):
        self.run_duplicate_flow({2: "sk-later-only"})

        self.assertEqual(os.environ.get("OPENAI_API_KEY"), "sk-later-only")

    def test_blank_duplicate_slots_keep_existing_env_key(self):
        os.environ["OPENAI_API_KEY"] = "sk-from-dotenv"

        self.run_duplicate_flow({})

        self.assertEqual(os.environ.get("OPENAI_API_KEY"), "sk-from-dotenv")


class TestApplyApiKeys(EnvIsolationMixin):
    def setUp(self):
        super().setUp()
        self.app = load_app(FakeStreamlit())

    def test_sets_new_key(self):
        env = {}
        applied = self.app.apply_api_keys({"OPENAI_API_KEY": "sk-new"}, environ=env)
        self.assertEqual(env, {"OPENAI_API_KEY": "sk-new"})
        self.assertEqual(applied, ["OPENAI_API_KEY"])

    def test_overrides_existing_key_with_new_value(self):
        env = {"OPENAI_API_KEY": "sk-old"}
        self.app.apply_api_keys({"OPENAI_API_KEY": "sk-new"}, environ=env)
        self.assertEqual(env["OPENAI_API_KEY"], "sk-new")

    def test_blank_values_are_ignored(self):
        for blank in ("", "   ", None):
            with self.subTest(blank=blank):
                env = {"OPENAI_API_KEY": "sk-old"}
                applied = self.app.apply_api_keys(
                    {"OPENAI_API_KEY": blank}, environ=env
                )
                self.assertEqual(env["OPENAI_API_KEY"], "sk-old")
                self.assertEqual(applied, [])

    def test_whitespace_is_stripped(self):
        env = {}
        self.app.apply_api_keys({"COHERE_API_KEY": "  sk-padded  "}, environ=env)
        self.assertEqual(env["COHERE_API_KEY"], "sk-padded")


if __name__ == "__main__":
    unittest.main()
