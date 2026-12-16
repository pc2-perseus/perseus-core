from urllib.parse import quote, urlencode

from fastapi import Request

from perseus.config import FRONTEND_URL, PERSEUS_PATH_PREFIX


def check_browser_file_request(request: Request) -> bool:
    if request.method != "GET":
        return False

    if "Perseus-Token" in request.headers:
        return False

    if "text/html" not in request.headers.get("Accept", "").lower():
        return False

    path = request.url.path
    prefix = PERSEUS_PATH_PREFIX.rstrip("/")

    if prefix and path.startswith(f"{prefix}/"):
        path = path[len(prefix) :]

    parts = path.split("/")
    return len(parts) == 4 and parts[1] == "file" and bool(parts[2] and parts[3])


def get_file_login_redirect_url(request: Request) -> str:
    raw_path = request.scope.get("raw_path")
    path = (
        raw_path.decode("ascii")
        if raw_path is not None
        else quote(request.url.path, "/")
    )
    prefix = PERSEUS_PATH_PREFIX.rstrip("/")

    if prefix and not (path == prefix or path.startswith(f"{prefix}/")):
        path = f"{prefix}{path}"

    if request.url.query:
        path = f"{path}?{request.url.query}"

    return f"{FRONTEND_URL.rstrip('/')}/?{urlencode({'next': path})}"
