"""The relay_sid cookie picks the caller's sandbox."""
import uuid

from fastapi import Request, Response

from .. import sandbox

COOKIE = "relay_sid"


def sid(request: Request, response: Response) -> str:
    value = request.cookies.get(COOKIE, "")
    if not sandbox.SID.match(value):
        value = uuid.uuid4().hex
        response.set_cookie(COOKIE, value, max_age=sandbox.MAX_AGE_SECONDS, samesite="lax", httponly=True)
    return value
