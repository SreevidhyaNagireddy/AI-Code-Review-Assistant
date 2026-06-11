import collections
import json
import pathlib
import re
import sqlite3
from typing import Dict, List, Tuple

from utils import JSONL_PATH, SQLITE_PATH


def _load_jsonl(path: pathlib.Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    records = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def _load_sqlite(path: pathlib.Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    conn = sqlite3.connect(path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT timestamp, provider, model, user_query, assistant_response, latency, error FROM conversation_logs"
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "timestamp": row[0],
            "provider": row[1],
            "model": row[2],
            "user_query": row[3],
            "assistant_response": row[4],
            "latency": row[5],
            "error": row[6],
        }
        for row in rows
    ]


def detect_irrelevant_responses(records: List[Dict[str, object]]) -> List[Tuple[str, str]]:
    fallback_signals = re.compile(
        r"\b(?:I don't know|I'm sorry|cannot|unable to|can't help|not sure|no information|no details)\b",
        flags=re.IGNORECASE,
    )
    results = []
    for entry in records:
        response = str(entry.get("assistant_response", ""))
        if fallback_signals.search(response):
            results.append((entry.get("user_query", ""), response))
    return results


def summarize(records: List[Dict[str, object]]) -> None:
    total = len(records)
    if total == 0:
        print("No conversation records found.")
        return

    errors = [entry for entry in records if entry.get("error")]
    error_rate = len(errors) / total * 100
    queries = [entry.get("user_query", "") for entry in records]
    top_queries = collections.Counter(queries).most_common(10)
    top_errors = collections.Counter(entry.get("error", "") for entry in errors).most_common(10)
    irrelevant = detect_irrelevant_responses(records)

    print("Conversation analytics")
    print("----------------------")
    print(f"Total exchanges: {total}")
    print(f"Error rate: {error_rate:.1f}%")
    print(f"Average latency: {sum((entry.get('latency') or 0) for entry in records) / total:.3f}s")
    print(f"Top user queries:")
    for query, count in top_queries:
        print(f"  - {count}x {query}")
    if top_errors:
        print("Top errors:")
        for error, count in top_errors:
            print(f"  - {count}x {error}")
    print(f"Irrelevant / fallback responses: {len(irrelevant)}")
    for user_query, response in irrelevant[:5]:
        print(f"  - Query: {user_query}")
        print(f"    Response: {response}")


if __name__ == "__main__":
    print("Loading conversation records...")
    jsonl_records = _load_jsonl(JSONL_PATH)
    sqlite_records = _load_sqlite(SQLITE_PATH)
    records = sqlite_records if sqlite_records else jsonl_records
    summarize(records)
