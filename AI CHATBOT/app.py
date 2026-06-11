import os
import streamlit as st

from llm_handler import LLMHandler
from memory import ConversationMemory
from prompt_engine import MODE_LABELS
from utils import get_api_key, get_default_model, load_environment, log_conversation

load_environment()

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()
DEFAULT_MODE = os.getenv("SYSTEM_MODE", "support").lower()

st.set_page_config(page_title="AI Support Chatbot", page_icon="🤖", layout="wide")

memory = ConversationMemory(max_context_messages=18)
memory.initialize()

if "provider" not in st.session_state:
    st.session_state.provider = DEFAULT_PROVIDER

if "show_timestamps" not in st.session_state:
    st.session_state.show_timestamps = True

style = """
<style>
.chat-message { margin-bottom: 16px; padding: 12px 16px; border-radius: 18px; max-width: 80%; }
.user-message { background: #dcf8c6; margin-left: auto; text-align: right; }
.assistant-message { background: #f1f0f0; margin-right: auto; text-align: left; }
.timestamp { color: #777; font-size: 0.8rem; margin-top: 4px; }
</style>
"""
st.markdown(style, unsafe_allow_html=True)

with st.sidebar:
    st.header("Chatbot Configuration")
    provider = st.selectbox(
        "LLM provider",
        ["openai", "gemini"],
        index=0 if DEFAULT_PROVIDER == "openai" else 1,
    )

    system_mode = st.selectbox(
        "System mode",
        list(MODE_LABELS.keys()),
        format_func=lambda key: MODE_LABELS[key],
        index=list(MODE_LABELS.keys()).index(DEFAULT_MODE) if DEFAULT_MODE in MODE_LABELS else 0,
    )

    if system_mode != st.session_state.system_mode:
        memory.update_system_mode(system_mode)

    model = st.text_input(
        "LLM model",
        value=os.getenv("LLM_MODEL", get_default_model(provider)),
    )
    temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.25, step=0.05)
    max_tokens = st.slider("Max tokens", min_value=128, max_value=1024, value=512, step=64)
    st.markdown("---")
    st.checkbox("Show timestamps", value=st.session_state.show_timestamps, key="show_timestamps")
    if st.button("Clear chat"):
        memory.reset()
        st.success("Conversation cleared.")

    st.markdown("---")
    st.subheader("Environment")
    st.write(f"**Provider key:** {'configured' if get_api_key(provider) else 'missing'}")
    st.write(f"**Provider:** {provider}")
    st.write(f"**Model:** {model}")
    st.info("Use .env or OS environment variables to configure your API key.")

st.title("AI-Powered Conversational Chatbot")
st.markdown(
    "A production-ready Streamlit SaaS-style chat interface with multi-turn memory, provider abstraction, and structured logging."
)

chat_container = st.container()
with chat_container:
    if not st.session_state.history:
        st.info("Start the conversation with a message below.")
    for message in st.session_state.history:
        role = message["role"]
        content = message["content"]
        timestamp = message.get("timestamp")
        if role == "user":
            st.markdown(f"<div class='chat-message user-message'>{content}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='chat-message assistant-message'>{content}</div>", unsafe_allow_html=True)
        if st.session_state.show_timestamps and timestamp:
            st.markdown(f"<div class='timestamp'>{timestamp}</div>", unsafe_allow_html=True)

with st.form(key="chat_form", clear_on_submit=True):
    user_input = st.text_area("Enter your message", height=140)
    send_button = st.form_submit_button("Send")

if send_button and user_input:
    memory.add_user_message(user_input)
    st.session_state.chat_status = "sending"
    llm = LLMHandler(
        provider=provider,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    with st.spinner("Generating a response..."):
        try:
            result = llm.generate_reply(memory.get_messages())
            assistant_text = result["text"]
            memory.add_assistant_message(assistant_text)
            st.session_state.last_response_latency = result["latency"]
            log_conversation(
                provider=provider,
                model=model,
                user_query=user_input,
                assistant_response=assistant_text,
                latency=result["latency"],
                error=None,
                metadata={
                    "system_mode": system_mode,
                    "provider": provider,
                },
            )
            st.success("Response received.")
        except Exception as exc:
            error_text = str(exc)
            log_conversation(
                provider=provider,
                model=model,
                user_query=user_input,
                assistant_response="",
                latency=0.0,
                error=error_text,
                metadata={"system_mode": system_mode, "provider": provider},
            )
            st.session_state.chat_status = "error"
            st.error(f"AI request failed: {error_text}")

st.markdown("---")
with st.expander("Conversation diagnostics"):
    st.write(f"Provider: **{provider}**")
    st.write(f"Mode: **{MODE_LABELS[system_mode]}**")
    st.write(f"Model: **{model}**")
    st.write(f"Messages in context: **{len(st.session_state.conversation)}**")
    st.write(f"Last latency: **{st.session_state.last_response_latency}s**")
    st.write(f"Logs saved in: **logs/conversation_logs.jsonl** and **logs/conversations.db**")
