from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .. import sandbox
from ..services import student
from .deps import sid
from .teacher import read, write

router = APIRouter(prefix="/api")


class StartIn(BaseModel):
    student_id: str


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=1000)


@router.get("/student/{student_id}/today")
def today(student_id: str, me: str = Depends(sid)):
    return read(me, student.today, student_id)


@router.get("/student/{student_id}/session")
def session_view(student_id: str, me: str = Depends(sid)):
    return read(me, student.view, student_id)


@router.post("/session/start")
def start(body: StartIn, me: str = Depends(sid)):
    return write(me, student.start_session, body.student_id)


@router.post("/session/{day_id}/pause")
def pause(day_id: int, me: str = Depends(sid)):
    with sandbox.session(me, write=True) as s:
        return student.pause(s, day_id)


@router.post("/session/{day_id}/next")
def advance(day_id: int, me: str = Depends(sid)):
    return write(me, student.advance, day_id)


@router.post("/call/{day_id}/turn")
def call_turn(day_id: int, body: AnswerIn, me: str = Depends(sid)):
    return write(me, student.call_turn, day_id, body.answer)


@router.post("/homework/{day_id}/answer")
def homework_answer(day_id: int, body: AnswerIn, me: str = Depends(sid)):
    return write(me, student.homework_answer, day_id, body.answer)


@router.post("/run/{day_id}/answer")
def run_answer(day_id: int, body: AnswerIn, me: str = Depends(sid)):
    return write(me, student.run_answer, day_id, body.answer)
