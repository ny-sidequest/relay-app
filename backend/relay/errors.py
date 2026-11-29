from fastapi import HTTPException


def missing(what: str) -> HTTPException:
    return HTTPException(404, f"{what} not found")


def conflict(why: str) -> HTTPException:
    return HTTPException(409, why)
