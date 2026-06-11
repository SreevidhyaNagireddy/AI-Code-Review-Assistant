import datetime
import streamlit as st

from prompt_engine import build_system_prompt


class ConversationMemory:
    def __init__(self, max_context_messages: int = 16):
        self.max_context_messages = max_context_messages

    def initialize(self) -> None:
        if "system_mode" not in st.session_state:
            st.session_state.system_mode = "support"

        if "conversation" not in st.session_state:
            st.session_state.conversation = [
                {"role": "system", "content": build_system_prompt(st.session_state.system_mode)}
            ]

        if "history" not in st.session_state:
            st.session_state.history = []

        if "chat_status" not in st.session_state:
            st.session_state.chat_status = "ready"

        if "last_response_latency" not in st.session_state:
            st.session_state.last_response_latency = 0.0

    def get_messages(self) -> list[dict]:
        return st.session_state.conversation

    def add_user_message(self, text: str) -> None:
        entry = {
            "role": "user",
            "content": text,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        }
        st.session_state.conversation.append(entry)
        st.session_state.history.append(entry)
        self._prune_context()

    def add_assistant_message(self, text: str) -> None:
        entry = {
            "role": "assistant",
            "content": text,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        }
        st.session_state.conversation.append(entry)
        st.session_state.history.append(entry)
        self._prune_context()

    def update_system_mode(self, mode: str) -> None:
        if mode != st.session_state.system_mode:
            st.session_state.system_mode = mode
            if st.session_state.conversation:
                st.session_state.conversation[0]["content"] = build_system_prompt(mode)

    def reset(self) -> None:
        st.session_state.conversation = [
            {"role": "system", "content": build_system_prompt(st.session_state.system_mode)}
        ]
        st.session_state.history = []
        st.session_state.chat_status = "ready"
        st.session_state.last_response_latency = 0.0

    def _prune_context(self) -> None:
        system_prompt = st.session_state.conversation[0:1]
        content_messages = [msg for msg in st.session_state.conversation[1:]
                            if msg["role"] in {"user", "assistant"}]
        if len(content_messages) <= self.max_context_messages:
            return
        trimmed_messages = content_messages[-self.max_context_messages :]
        st.session_state.conversation = system_prompt + trimmed_messages
