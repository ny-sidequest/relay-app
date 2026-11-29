from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import sandbox
from .api.core import router as core_router
from .api.demo import router as demo_router
from .api.parent import router as parent_router
from .api.student import router as student_router
from .api.teacher import router as teacher_router
from .web import router as web_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    sandbox.build_seed()
    yield


app = FastAPI(title="Relay", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)
app.include_router(core_router)
app.include_router(teacher_router)
app.include_router(student_router)
app.include_router(parent_router)
app.include_router(demo_router)
app.include_router(web_router)
