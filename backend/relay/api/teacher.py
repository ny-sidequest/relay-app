from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .. import sandbox
from ..services import teacher
from .deps import sid

router = APIRouter(prefix="/api")


def read(me, fn, *args):
    with sandbox.session(me) as s:
        return fn(s, sandbox.curriculum(), *args)


def write(me, fn, *args):
    with sandbox.session(me, write=True) as s:
        return fn(s, sandbox.curriculum(), *args)


class ParseIn(BaseModel):
    teacher_id: str
    section: str
    transcript: str = Field(min_length=1, max_length=2000)


class ConfirmIn(BaseModel):
    continuity: str | None = Field(default=None, pattern="^(continues|revision|gap)$")
    sections: list[str] | None = None


class HomeworkIn(BaseModel):
    log_id: int
    question_ids: list[str] = Field(default=[], max_length=10)
    own: list[str] = Field(default=[], max_length=5)
    none: bool = False
    send: bool = False


class VoiceIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class ChoiceIn(BaseModel):
    choice: str = Field(pattern="^(reteach|move_on)$")


@router.get("/teacher/{teacher_id}/today")
def today(teacher_id: str, me: str = Depends(sid)):
    return read(me, teacher.today, teacher_id)


@router.get("/teacher/{teacher_id}/log/{section}")
def log_view(teacher_id: str, section: str, me: str = Depends(sid)):
    return read(me, teacher.log_view, teacher_id, section)


@router.get("/teacher/{teacher_id}/report/{section}")
def report(teacher_id: str, section: str, me: str = Depends(sid)):
    return read(me, teacher.report, teacher_id, section)


@router.get("/teacher/{teacher_id}/class/{section}")
def class_page(teacher_id: str, section: str, me: str = Depends(sid)):
    return read(me, teacher.class_page, teacher_id, section)


@router.get("/teacher/{teacher_id}/whatsapp")
def whatsapp(teacher_id: str, me: str = Depends(sid)):
    with sandbox.session(me) as s:
        return teacher.whatsapp(s, teacher_id)


@router.post("/log/parse")
def parse(body: ParseIn, me: str = Depends(sid)):
    return write(me, teacher.parse_log, body.teacher_id, body.section, body.transcript)


@router.post("/log/{log_id}/confirm")
def confirm(log_id: int, body: ConfirmIn, me: str = Depends(sid)):
    return write(me, teacher.confirm_log, log_id, body.continuity, body.sections)


@router.get("/log/{log_id}/suggestions")
def suggestions(log_id: int, me: str = Depends(sid)):
    return read(me, teacher.homework_view, log_id)


@router.post("/log/{log_id}/homework/voice")
def homework_voice(log_id: int, body: VoiceIn, me: str = Depends(sid)):
    return write(me, teacher.add_by_voice, log_id, body.text)


@router.post("/homework")
def save_homework(body: HomeworkIn, me: str = Depends(sid)):
    return write(me, teacher.save_homework, body.log_id, body.question_ids, body.own, body.none, body.send)


@router.post("/log/{log_id}/next-step")
def next_step(log_id: int, body: ChoiceIn, me: str = Depends(sid)):
    with sandbox.session(me, write=True) as s:
        return teacher.choose_next(s, log_id, body.choice)
