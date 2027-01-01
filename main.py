import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import httpx

app = FastAPI(title="API Monitor")


class URLRequest(BaseModel):
    url: HttpUrl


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

        return {
            "url": target_url,
            "status_code": response.status_code,
            "is_up": response.is_success,
            "latency_ms": latency_ms,
        }
    except httpx.TimeoutException:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "url": target_url,
            "status_code": None,
            "is_up": False,
            "latency_ms": latency_ms,
            "error": "Request timed out",
        }
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Request failed: {exc}")