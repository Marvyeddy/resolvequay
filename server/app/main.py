from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version=settings.app_version,
)


@app.get("/")
async def root():
    return {"message": "Welcome to ResolveQuay"}


@app.get("/health")
async def health():
    return {"status": "Healthy"}
