from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from app.main import app


async def asgi_request(method: str, path: str, payload: Any = None) -> tuple[int, dict[str, Any]]:
    body = payload if isinstance(payload, bytes) else b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    sent: list[dict[str, Any]] = []
    received = False

    async def receive() -> dict[str, Any]:
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
        "query_string": b"", "root_path": "", "server": ("test", 80), "client": ("test", 123),
        "headers": [(b"host", b"test"), (b"content-type", b"application/json")], "state": {},
    }
    await asyncio.wait_for(app(scope, receive, send), timeout=8)
    status = next(message["status"] for message in sent if message["type"] == "http.response.start")
    response_body = b"".join(message.get("body", b"") for message in sent if message["type"] == "http.response.body")
    return status, json.loads(response_body)


def _assert_expected(actual_status: int, actual: dict[str, Any], expected: dict[str, Any]) -> None:
    assert actual_status == expected["status"]
    wanted = expected["body"]
    if "explanation" in wanted:
        assert isinstance(actual.get("explanation"), str) and actual["explanation"]
        actual = {k: v for k, v in actual.items() if k != "explanation"}
        wanted = {k: v for k, v in wanted.items() if k != "explanation"}
    assert actual == wanted


def test_health():
    assert {(route.path, tuple(sorted(route.methods or ()))) for route in app.routes} == {
        ("/health", ("GET",)), ("/decide", ("POST",))
    }
    assert asyncio.run(asgi_request("GET", "/health")) == (200, {"status": "ok"})


def test_night_zero_exact_replay():
    async def replay() -> None:
        data = json.loads(Path("Night_Watch_Night_0.json").read_text(encoding="utf-8"))
        deliveries = data["deliveries"]
        index = 0
        while index < len(deliveries):
            delivery = deliveries[index]
            if delivery["wave"] == "ooo":
                block = delivery["block"]
                group = []
                while index < len(deliveries) and deliveries[index].get("block") == block:
                    group.append(deliveries[index]); index += 1
                order = next(w["order"] for w in data["waves"] if w["kind"] == "ooo")
                by_seq = {d["event"]["seq"]: d for d in group}
                tasks = []
                for seq in order:
                    tasks.append(asyncio.create_task(asgi_request("POST", "/decide", by_seq[seq]["event"])))
                    await asyncio.sleep(0.02)
                responses = await asyncio.gather(*tasks)
                for seq, (status, body) in zip(order, responses): _assert_expected(status, body, by_seq[seq])
            else:
                status, body = await asgi_request("POST", "/decide", delivery["event"])
                _assert_expected(status, body, delivery)
                index += 1
    asyncio.run(replay())
