from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .. import sandbox
from ..services import parent
from .deps import sid
from .teacher import read, write

router = APIRouter(prefix="/api")


class AskIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@router.get("/parent/{guardian_id}/thread")
def thread(guardian_id: str, me: str = Depends(sid)):
    return read(me, parent.thread, guardian_id)


@router.post("/parent/{guardian_id}/ask")
def ask(guardian_id: str, body: AskIn, me: str = Depends(sid)):
    return write(me, parent.ask, guardian_id, body.text)


@router.post("/notification/{notification_id}/played")
def played(notification_id: int, me: str = Depends(sid)):
    with sandbox.session(me, write=True) as s:
        return parent.played(s, notification_id)
