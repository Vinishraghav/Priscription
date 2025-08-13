import os
import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "extractions.db")
DB_PATH = os.path.abspath(DB_PATH)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS extractions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT,
    language TEXT,
    confidence REAL,
    processing_time REAL,
    raw_text TEXT,
    structured_json TEXT,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_extractions_created_at ON extractions(created_at);
CREATE INDEX IF NOT EXISTS idx_extractions_filename ON extractions(filename);
"""

def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return conn

def init_db() -> None:
    conn = _connect()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()

def save_extraction(
    *,
    filename: str,
    language: Optional[str],
    confidence: Optional[float],
    processing_time: Optional[float],
    raw_text: str,
    structured: Dict[str, Any]
) -> int:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO extractions (filename, language, confidence, processing_time, raw_text, structured_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                language or "eng",
                float(confidence) if confidence is not None else None,
                float(processing_time) if processing_time is not None else None,
                raw_text,
                json.dumps(structured, ensure_ascii=False),
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def get_history(limit: int = 50, search: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = _connect()
    try:
        cur = conn.cursor()
        if search:
            q = f"%{search.lower()}%"
            cur.execute(
                """
                SELECT id, filename, language, confidence, processing_time, raw_text, structured_json, created_at
                FROM extractions
                WHERE lower(filename) LIKE ? OR lower(raw_text) LIKE ?
                ORDER BY datetime(created_at) DESC
                LIMIT ?
                """,
                (q, q, limit),
            )
        else:
            cur.execute(
                """
                SELECT id, filename, language, confidence, processing_time, raw_text, structured_json, created_at
                FROM extractions
                ORDER BY datetime(created_at) DESC
                LIMIT ?
                """,
                (limit,),
            )
        rows = cur.fetchall()
        results: List[Dict[str, Any]] = []
        for r in rows:
            results.append(
                {
                    "id": r[0],
                    "filename": r[1],
                    "language": r[2],
                    "confidence": r[3],
                    "processing_time": r[4],
                    "raw_text": r[5],
                    "structured": json.loads(r[6]) if r[6] else {},
                    "created_at": r[7],
                }
            )
        return results
    finally:
        conn.close()
