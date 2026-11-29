from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import models as M
from .. import sandbox
from ..services import demo, notify
from ..world import CLOCKS
from .deps import sid
from .teacher import read, write

router = APIRouter(prefix="/api/demo")


class SceneIn(BaseModel):
    scene: int = Field(ge=0, le=demo.LAST)


class ScenarioIn(BaseModel):
    scenario: str


class ClockIn(BaseModel):
    clock: str


class TeachIn(BaseModel):
    section: str = Field(default="7B", pattern="^7[AB]$")


@router.get("/state")
def state(me: str = Depends(sid)):
    return read(me, demo.state)


@router.post("/scene")
def scene(body: SceneIn, me: str = Depends(sid)):
    return write(me, demo.goto, body.scene)


@router.post("/play")
def play(me: str = Depends(sid)):
    """Perform the current scene's action with sample data."""
    def run(s, cur):
        current = s.get(M.SandboxMeta, 1).scene
        demo.goto(s, cur, current)
        demo.act(s, cur, current)

    return write(me, run)


@router.post("/scenario")
def scenario(body: ScenarioIn, me: str = Depends(sid)):
    """A scenario starts from a clean sandbox, at the first scene."""
    if body.scenario not in demo.SCENARIOS:
        raise HTTPException(422, f"scenario must be one of {list(demo.SCENARIOS)}")
    sandbox.reset(me, body.scenario)
    return {"ok": True}


@router.post("/reset")
def reset(me: str = Depends(sid)):
    sandbox.reset(me)
    return {"ok": True}


@router.post("/clock")
def clock(body: ClockIn, me: str = Depends(sid)):
    if body.clock not in CLOCKS:
        raise HTTPException(422, f"clock must be one of {list(CLOCKS)}")

    def run(s, cur):
        meta = s.get(M.SandboxMeta, 1)
        meta.clock = CLOCKS[body.clock]
        s.add(meta)
        s.flush()
        notify.tick(s, cur)

    write(me, run)
    return {"ok": True}


@router.post("/teach")
def teach(body: TeachIn, me: str = Depends(sid)):
    """Shortcut for judges exploring as a child or parent first: Sharma ji's sample day."""
    write(me, demo.teach, body.section)
    return {"ok": True}
