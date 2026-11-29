from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .. import models as M
from .. import sandbox
from ..world import CLOCKS
from .deps import sid

router = APIRouter(prefix="/api")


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


class ClockIn(BaseModel):
    clock: str


@router.post("/demo/clock")
def set_clock(body: ClockIn, me: str = Depends(sid)):
    from fastapi import HTTPException

    if body.clock not in CLOCKS:
        raise HTTPException(422, f"clock must be one of {list(CLOCKS)}")
    with sandbox.session(me, write=True) as s:
        meta = s.get(M.SandboxMeta, 1)
        meta.clock = CLOCKS[body.clock]
        s.add(meta)
    return {"ok": True}
