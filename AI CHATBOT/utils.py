import datetime
import json
import os
import pathlib
import sqlite3
from typing import Any, Dict

from dotenv import load_dotenv

LOG_DIR = pathlib.Path("logs")
LOG_DIR.mkdir(exist_ok=True)
SQLITE_PATH = LOG_DIR / "conversations.db"
JSONL_PATH = LOG_DIR / "conversation_logs.jsonl"


def load_environment() -> None:
    load_dotenv()


def format_timestamp(dt: datetime.datetime | None = None) -> str:
    dt = dt or datetime.datetime.utcnow()
    return dt.replace(microsecond=0).isoformat() + "Z"


def get_default_model(provider: str) -> str:
    provider = provider.lower()
    if provider == "gemini":
        return os.getenv("LLM_MODEL", "gemini-1.5-pro")
    return os.getenv("LLM_MODEL", "gpt-4o-mini")


def get_api_key(provider: str) -> str:
    provider = provider.lower()
    if provider == "gemini":
        return os.getenv("GEMINI_API_KEY", "")
    return os.getenv("OPENAI_API_KEY", "")


def write_jsonl(record: Dict[str, Any], path: pathlib.Path = JSONL_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def ensure_sqlite_store() -> sqlite3.Connection:
    conn = sqlite3.connect(SQLITE_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS conversation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            user_query TEXT NOT NULL,
            assistant_response TEXT NOT NULL,
            latency REAL,
            error TEXT,
            metadata TEXT
        )
        """
    )
    conn.commit()
    return conn


def log_conversation(
    provider: str,
    model: str,
    user_query: str,
    assistant_response: str,
    latency: float,
    error: str | None = None,
    metadata: Dict[str, Any] | None = None,
) -> None:
    timestamp = format_timestamp()
    record = {
        "timestamp": timestamp,
        "provider": provider,
        "model": model,
        "user_query": user_query,
        "assistant_response": assistant_response,
        "latency": latency,
        "error": error,
        "metadata": metadata or {},
    }
    write_jsonl(record)

    conn = ensure_sqlite_store()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO conversation_logs (timestamp, provider, model, user_query, assistant_response, latency, error, metadata) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            timestamp,
            provider,
            model,
            user_query,
            assistant_response,
            latency,
            error,
            json.dumps(metadata or {}),
        ),
    )
    conn.commit()
    conn.close()


def parse_api_error(error: Exception) -> str:
    return str(error).strip()
