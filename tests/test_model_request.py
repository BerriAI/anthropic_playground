"""Unit tests for model_request. No live API calls are made.

If litellm is not installed, a stub module is injected so model_request
can be imported; every test replaces the completion function with a mock.
"""
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import litellm  # noqa: F401
except ImportError:
    stub = types.ModuleType("litellm")
    stub.completion = None
    sys.modules["litellm"] = stub

import model_request


class GetModelOutputTests(unittest.TestCase):
    def test_success_returns_message_content(self):
        response = {"choices": [{"message": {"content": "hello there"}}]}
        with mock.patch.object(
            model_request, "completion", return_value=response
        ) as fake_completion:
            result = model_request.get_model_output("hi", "openai/gpt-4")

        self.assertEqual(result, "hello there")
        fake_completion.assert_called_once_with(
            messages=[{"role": "user", "content": "hi"}],
            model="openai/gpt-4",
        )

    def test_provider_exception_returns_error_string(self):
        with mock.patch.object(
            model_request,
            "completion",
            side_effect=Exception("rate limit exceeded"),
        ):
            result = model_request.get_model_output("hi", "anthropic/claude-2")

        self.assertEqual(result, "got error calling LLM API rate limit exceeded")

    def test_malformed_response_returns_error_string(self):
        with mock.patch.object(model_request, "completion", return_value={}):
            result = model_request.get_model_output("hi", "openai/gpt-4")

        self.assertTrue(result.startswith("got error calling LLM API"))


class GetModelOutputThreadTests(unittest.TestCase):
    def test_stores_output_at_index(self):
        response = {"choices": [{"message": {"content": "threaded reply"}}]}
        outputs = ["", "", ""]
        with mock.patch.object(model_request, "completion", return_value=response):
            model_request.get_model_output_thread("hi", "openai/gpt-4", outputs, 1)

        self.assertEqual(outputs, ["", "threaded reply", ""])

    def test_stores_error_string_on_exception(self):
        outputs = [""]
        with mock.patch.object(
            model_request, "completion", side_effect=Exception("boom")
        ):
            model_request.get_model_output_thread("hi", "openai/gpt-4", outputs, 0)

        self.assertEqual(outputs, ["got error calling LLM API boom"])


if __name__ == "__main__":
    unittest.main()
