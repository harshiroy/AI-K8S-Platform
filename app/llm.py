import json
import os
import google.generativeai as genai


MODEL_NAME = "gemini-2.5-flash"


def _build_prompt(question, context):
    """Create a grounded prompt for Kubernetes troubleshooting answers."""
    return f"""
You are an AI Kubernetes Assistant for a final-year engineering project.

Answer using the supplied live metrics and Kubernetes state.

Be concise, practical, and beginner-friendly.

If data is unavailable, say what is missing and suggest the next command/check.

Cluster context:
{json.dumps(context, indent=2)}

User question:
{question}
"""


def ask_gemini(question, context):
    """Send the user's question and cluster context to Gemini."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return (
            "Gemini is not configured. Set the GEMINI_API_KEY environment "
            "variable, restart Flask, and try again."
        )

    try:
        genai.configure(api_key=api_key)

        model = genai.GenerativeModel(MODEL_NAME)

        response = model.generate_content(
            _build_prompt(question, context)
        )

        text = getattr(response, "text", "").strip()

        if not text:
            return "Gemini returned an empty response. Please try again."

        return text

    except Exception as exc:
        return f"AI assistant error: {exc}"