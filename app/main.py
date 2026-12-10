from __future__ import annotations

import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from nightwatch.engine import NightWatch
from nightwatch.errors import APIError
from nightwatch.validation import validate_envelope


app = FastAPI(title="NIGHT WATCH", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)
engine = NightWatch()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/decide")
async def decide(request: Request) -> JSONResponse:
    try:
        raw = await request.body()
        try:
            event = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise APIError(400, "MALFORMED_JSON")
        validate_envelope(event)
        status, body = await engine.submit(event)
        return JSONResponse(body, status_code=status)
    except APIError as exc:
        return JSONResponse({"error": exc.code}, status_code=exc.status)
