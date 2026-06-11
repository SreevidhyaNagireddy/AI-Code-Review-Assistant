# AI-Powered Conversational Chatbot (Streamlit SaaS App)

A modular customer-support chatbot application built with Streamlit, designed to showcase a real SaaS-style AI workflow using OpenAI or Gemini.

## Project Architecture

- `app.py` — Streamlit frontend and chat interface
- `llm_handler.py` — OpenAI/Gemini REST wrapper with retry and response parsing
- `memory.py` — session-based conversation memory manager and context pruning
- `prompt_engine.py` — system prompt templates and dynamic prompt builder
- `utils.py` — environment loading, logging, SQLite persistence, and helpers
- `analytics.py` — log analytics script for failure patterns and usage insights
- `.env.example` — example environment variable configuration

## Features

- Provider-agnostic LLM integration (`openai` / `gemini`)
- Multi-turn session context with memory pruning
- Chat UI styled for SaaS / customer support workflows
- System mode selector: Support Bot, General Assistant, Sales Bot
- REST API wrapper with retry logic and value error handling
- Conversation logging to JSONL and SQLite for analytics
- Analytics tooling for error rates, repeated queries, and irrelevant responses
- Environment-based configuration only; no hardcoded secret keys

## Installation

```bash
pip install -r requirements.txt
```

## Setup

1. Copy `.env.example` to `.env`
2. Add your API key(s):

```bash
setx OPENAI_API_KEY "your_openai_api_key"
setx GEMINI_API_KEY "your_gemini_api_key"
```

3. Optional environment variables:

- `LLM_PROVIDER=openai` or `gemini`
- `LLM_MODEL=gpt-4o-mini` or `gemini-1.5-pro`
- `OPENAI_API_BASE=https://api.openai.com`
- `GEMINI_API_URL=https://gemini.googleapis.com`

## Run the App

```bash
streamlit run app.py
```

Open the URL shown in your terminal to use the chatbot.

## Analytics

Run the analytics script to inspect logged conversations and failure patterns:

```bash
python analytics.py
```

This script reports:

- total exchanges
- error rate
- average response latency
- top repeated queries
- top error messages
- detected irrelevant / fallback responses

## Deployment Notes

- Keep API keys in environment variables, never commit secrets.
- Streamlit Cloud, Heroku, or any Python host is supported.
- Ensure `requirements.txt` and `.env` variables are configured in the deployment environment.

## Logging

Logs are stored in `logs/conversation_logs.jsonl` and `logs/conversations.db`.

Each record contains:

- user query
- assistant response
- timestamp
- provider and model
- latency
- error details if any

## Recommended Improvements

For production readiness, consider:

- secure secret storage and key rotation
- token usage monitoring and cost control
- extended analytics dashboards
- access controls and rate limiting
