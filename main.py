import sqlite3
import time
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import httpx

app = FastAPI(title="API Monitor")
DB_FILE = "checks.db"


def init_db():
    """Create the url_checks table if it does not already exist."""
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS url_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                status_code INTEGER,
                is_up BOOLEAN NOT NULL,
                latency_ms REAL NOT NULL,
                error TEXT,
                checked_at TEXT NOT NULL
            )
            """
        )


init_db()


class URLRequest(BaseModel):
    url: HttpUrl


def save_check(
    url: str,
    status_code: int | None,
    is_up: bool,
    latency_ms: float,
    error: str | None = None,
) -> str:
    """Save a single URL check result into SQLite and return the timestamp."""
    checked_at = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            """
            INSERT INTO url_checks (url, status_code, is_up, latency_ms, error, checked_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (url, status_code, int(is_up), latency_ms, error, checked_at),
        )
    return checked_at


@app.get("/")
def read_root():
    return {"message": "API Monitor is running"}


@app.post("/check")
async def check_url(payload: URLRequest):
    target_url = str(payload.url)
    start = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(target_url)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        is_up = response.is_success
        checked_at = save_check(target_url, response.status_code, is_up, latency_ms)

        return {
            "url": target_url,
            "status_code": response.status_code,
            "is_up": is_up,
            "latency_ms": latency_ms,
            "checked_at": checked_at,
        }
    except httpx.TimeoutException:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        checked_at = save_check(
            target_url, None, False, latency_ms, "Request timed out"
        )
        return {
            "url": target_url,
            "status_code": None,
            "is_up": False,
            "latency_ms": latency_ms,
            "error": "Request timed out",
            "checked_at": checked_at,
        }
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Request failed: {exc}")


@app.get("/history")
def get_history(limit: int = 20):
    """Return the most recent URL checks from SQLite."""
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM url_checks ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]