DEFAULT_SYSTEM_PROMPT = """
You are an AI-powered customer support assistant. Your goal is to help users quickly and politely by understanding intent,
answering questions accurately, and maintaining the context of the multi-turn conversation.

- Keep responses concise but complete.
- Use a friendly, professional tone.
- If you do not know the answer, say so clearly and offer to escalate or suggest next steps.
- Keep the conversation on topic unless the user asks to change subjects.
"""

FAILURE_PATTERNS_PROMPT = """
Please analyze the conversation history for failure patterns such as:
- irrelevant or off-topic answers
- missing user intent
- repeated instructions
- lack of follow-up question when the user's request is unclear
Return a short, structured list of improvement suggestions.
"""


def build_system_prompt():
    return DEFAULT_SYSTEM_PROMPT.strip()
