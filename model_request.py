"""Model request/response helpers for the LiteLLM playground app.

Extracted from app.py so the completion call and response/error handling
can be imported and tested without Streamlit.
"""
from litellm import completion


def get_model_output(prompt, model_name):
    """Call the model and return its text output, or an error string."""
    try:
        messages = [
            {"role": "user", "content": prompt},
        ]
        response = completion(messages=messages, model=model_name)

        return response['choices'][0]['message']['content']
    except Exception as e:
        return f"got error calling LLM API {e}"


def get_model_output_thread(prompt, model_name, outputs, idx):
    """Thread target: store the model output at outputs[idx]."""
    output = get_model_output(prompt, model_name)
    outputs[idx] = output
