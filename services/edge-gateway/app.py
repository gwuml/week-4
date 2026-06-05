import os

import httpx
from fastapi import FastAPI, Request, Response


APEX_UI_URL = os.getenv("APEX_UI_URL", "http://apex-ui:80")
APEX_API_URL = os.getenv("APEX_API_URL", "http://apex-api:8000")
SCOREBOARD_URL = os.getenv("SCOREBOARD_URL", "http://scoreboard:8000")

app = FastAPI(title="APEX edge-gateway", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "edge-gateway"}


def target_for(path: str) -> tuple[str, str]:
    if path == "api" or path.startswith("api/"):
        return APEX_API_URL, path
    if path == "scoreboard" or path.startswith("scoreboard/"):
        return SCOREBOARD_URL, path[len("scoreboard"):].lstrip("/")
    if path == "arena" or path.startswith("arena/"):
        return SCOREBOARD_URL, path
    return APEX_UI_URL, path


async def proxy(req: Request, path: str) -> Response:
    base_url, downstream_path = target_for(path)
    query = req.url.query
    url = f"{base_url.rstrip('/')}/{downstream_path}"
    if query:
        url = f"{url}?{query}"
    # Strip surrounding whitespace from forwarded header values. A client can
    # send a malformed value such as "Bearer " with a trailing space, which the
    # downstream HTTP client rejects as an illegal header. Sanitizing here lets
    # the API apply its own auth rules and return a clean 401 instead of a 500.
    headers = {
        key: value.strip()
        for key, value in req.headers.items()
        if key.lower() not in {"host", "content-length"}
    }
    body = await req.body()
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            upstream = await client.request(req.method, url, headers=headers, content=body)
    except httpx.HTTPError as exc:
        return Response(content=f"upstream request failed: {exc}".encode(), status_code=502, media_type="text/plain")
    excluded = {"content-encoding", "transfer-encoding", "connection"}
    response_headers = {key: value for key, value in upstream.headers.items() if key.lower() not in excluded}
    return Response(content=upstream.content, status_code=upstream.status_code, headers=response_headers, media_type=upstream.headers.get("content-type"))


@app.api_route("/", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def root(req: Request) -> Response:
    return await proxy(req, "")


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def route(req: Request, path: str) -> Response:
    return await proxy(req, path)
