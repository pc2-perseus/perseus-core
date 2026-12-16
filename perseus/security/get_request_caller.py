from fastapi import Request

from perseus.security.get_token_username import get_token_username


def get_request_caller(request: Request) -> str | None:
    if hasattr(request.state, "caller"):
        return request.state.caller

    token = request.headers.get("Perseus-Token")

    if token is None:
        token = request.cookies.get("session")

    caller = get_token_username(token) if token is not None else None
    request.state.caller = caller

    return caller
