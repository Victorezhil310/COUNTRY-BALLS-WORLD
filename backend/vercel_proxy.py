"""Vercel frontend and authenticated API proxy for the persistent Render service."""

from __future__ import annotations

import ipaddress
import os
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
_HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}

app = FastAPI(title="Country World Studio Web Gateway")
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


def _backend_url() -> str:
    value = os.getenv("RENDER_BACKEND_URL", "").strip()
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise HTTPException(
            503,
            "The render backend is not connected. Configure RENDER_BACKEND_URL in Vercel.",
        )
    if not os.getenv("RENDER_PROXY_TOKEN"):
        raise HTTPException(503, "The Render proxy token is not configured in Vercel.")
    return value.rstrip("/")


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-vercel-forwarded-for") or request.headers.get("x-forwarded-for", "")
    candidate = forwarded.split(",", 1)[0].strip()
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return "unknown"


@app.api_route(
    "/api/{api_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)
async def proxy_api(api_path: str, request: Request) -> StreamingResponse:
    backend_url = _backend_url()
    target_url = f"{backend_url}/api/{api_path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    request_headers = {
        name: value
        for name, value in request.headers.items()
        if name.lower() in {"accept", "content-type", "range", "if-range", "if-none-match", "if-modified-since"}
    }
    request_headers["x-render-proxy-token"] = os.environ["RENDER_PROXY_TOKEN"]
    request_headers["x-studio-client-ip"] = _client_ip(request)
    client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=10, read=None, write=60, pool=10),
        follow_redirects=False,
    )
    try:
        upstream_request = client.build_request(
            request.method,
            target_url,
            headers=request_headers,
            content=await request.body(),
        )
        upstream_response = await client.send(upstream_request, stream=True)
    except httpx.RequestError as exc:
        await client.aclose()
        raise HTTPException(502, "The render backend could not be reached.") from exc

    response_headers = {
        name: value
        for name, value in upstream_response.headers.items()
        if name.lower() not in _HOP_BY_HOP_HEADERS
    }

    async def stream_response():
        try:
            async for chunk in upstream_response.aiter_raw():
                yield chunk
        finally:
            await upstream_response.aclose()
            await client.aclose()

    return StreamingResponse(
        stream_response(),
        status_code=upstream_response.status_code,
        headers=response_headers,
    )
