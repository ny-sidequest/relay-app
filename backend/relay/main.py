from fastapi import FastAPI

from .web import router as web_router

app = FastAPI(title="Relay", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.get("/api/health")
def health():
    return {"ok": True}


app.include_router(web_router)
