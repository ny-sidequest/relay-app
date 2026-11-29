from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import select

from .. import models as M
from .. import sandbox
from ..services import demo, notify
from ..providers import llm
from ..world import CLOCKS, SCHOOL_NAME
from .deps import sid

router = APIRouter(prefix="/api")


@router.get("/meta")
def app_meta(me: str = Depends(sid)):
    with sandbox.session(me) as s:
        students = s.exec(select(M.Student).order_by(M.Student.section_id, M.Student.roll)).all()
        guardians = {g.student_id: g for g in s.exec(select(M.Guardian))}
        return {"ai_mode": llm.ai_mode(), "tts": "browser", "school": SCHOOL_NAME,
                "teachers": [t.model_dump() for t in s.exec(select(M.Teacher))],
                "students": [{"id": x.id, "name": x.name, "section": x.section_id, "guardian_id": guardians[x.id].id,
                              "guardian": f"{guardians[x.id].relation} · {guardians[x.id].name}"} for x in students]}


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/sync")
def sync(since: int = 0, me: str = Depends(sid)):
    with sandbox.session(me) as s:
        meta = s.get(M.SandboxMeta, 1)
        return {"version": meta.version, "changed": meta.version != since, "clock": meta.clock,
                "scenario": meta.scenario, "scene": meta.scene}


@router.post("/demo/reset")
def reset(me: str = Depends(sid)):
    sandbox.reset(me, "normal")
    return {"ok": True}


class TeachIn(BaseModel):
    section: str = "7B"


@router.post("/demo/teach")
def teach(body: TeachIn, me: str = Depends(sid)):
    """Shortcut for judges exploring as a child or parent first: Sharma ji's sample day."""
    with sandbox.session(me, write=True) as s:
        demo.teach(s, sandbox.curriculum(), "7A" if body.section == "7A" else "7B")
    return {"ok": True}


class ClockIn(BaseModel):
    clock: str


@router.post("/demo/clock")
def set_clock(body: ClockIn, me: str = Depends(sid)):
    if body.clock not in CLOCKS:
        raise HTTPException(422, f"clock must be one of {list(CLOCKS)}")
    with sandbox.session(me, write=True) as s:
        meta = s.get(M.SandboxMeta, 1)
        meta.clock = CLOCKS[body.clock]
        s.add(meta)
        s.flush()
        notify.tick(s, sandbox.curriculum())
    return {"ok": True}
