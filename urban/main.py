"""Serve the application and its bounded same-origin analysis API."""

import asyncio
import logging
import os
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from threadpoolctl import threadpool_limits

from urban.analysis import analyze
from urban.schema import Analysis

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = Path(__file__).parent / "data" / "beijing.csv"
MAX_BYTES = 2_000_000
RATE = int(os.getenv("URBAN_REQUESTS_PER_MINUTE", "20"))
app = FastAPI(title="UrbanAnomaly", version="0.1.0")
logger = logging.getLogger("uvicorn.error")
slot = threading.BoundedSemaphore(1)
clients: dict[str, tuple[int, int]] = {}


@app.middleware("http")
async def response_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def run_analysis(feeds, sensitivity):
    with threadpool_limits(limits=1):
        return analyze(feeds, sensitivity)


async def process(feeds: list[bytes], sensitivity: float):
    if not slot.acquire(blocking=False):
        raise HTTPException(503, "Analysis is busy. Try again shortly.", headers={"Retry-After": "2"})
    started = time.monotonic()
    try:
        result = await run_in_threadpool(run_analysis, feeds, sensitivity)
    except ValueError as error:
        logger.info("analysis_rejected duration_ms=%.0f", (time.monotonic() - started) * 1000)
        raise HTTPException(422, str(error)) from None
    finally:
        slot.release()
    logger.info("analysis_completed duration_ms=%.0f", (time.monotonic() - started) * 1000)
    return Analysis.model_validate(result)


def limit(request: Request):
    minute = int(time.monotonic() // 60)
    client = request.client.host if request.client else "unknown"
    for key, (window, _) in list(clients.items()):
        if window != minute:
            del clients[key]
    _, count = clients.get(client, (minute, 0))
    if count >= RATE or (client not in clients and len(clients) >= 4096):
        raise HTTPException(429, "Analysis limit reached. Try again in a minute.", headers={"Retry-After": "60"})
    clients[client] = (minute, count + 1)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/sample.csv")
def sample_csv():
    return Response(SAMPLE.read_bytes(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="beijing-uci-sample.csv"',
    })


@app.get("/api/sample")
async def sample(request: Request, response: Response, sensitivity: float = 0.05) -> Analysis:
    if not 0.01 <= sensitivity <= 0.2:
        raise HTTPException(422, "Choose a sensitivity between 0.01 and 0.20.")
    limit(request)
    response.headers["Cache-Control"] = "no-store"
    return await process([SAMPLE.read_bytes()], sensitivity)


@app.post("/api/analyze", openapi_extra={
    "requestBody": {
        "required": True,
        "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
    },
})
async def upload(request: Request, response: Response, sensitivity: float = 0.05) -> Analysis:
    if not 0.01 <= sensitivity <= 0.2:
        raise HTTPException(422, "Choose a sensitivity between 0.01 and 0.20.")
    if request.headers.get("content-type", "").split(";")[0].lower() != "text/csv":
        raise HTTPException(415, "Send UTF-8 CSV with Content-Type: text/csv.")
    limit(request)
    body = bytearray()
    try:
        async with asyncio.timeout(15):
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_BYTES:
                    raise HTTPException(413, "Combined CSV upload exceeds 2 MB.")
                body.extend(chunk)
    except TimeoutError:
        raise HTTPException(408, "CSV upload took longer than 15 seconds.") from None
    # Multiple CSVs are packed as independently parsed sections by the frontend.
    feeds = bytes(body).split(b"\x1e")
    if not 1 <= len(feeds) <= 4:
        raise HTTPException(422, "Submit up to four CSV feeds per analysis.")
    response.headers["Cache-Control"] = "no-store"
    return await process(feeds, sensitivity)


DIST = ROOT / "web" / "dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="web")
