from fastapi import FastAPI

version = "v1"

app = FastAPI(
    title="ResolveQuay",
    description="AI-powered support and incident resolution platform",
    version="1.0.0",
    docs_url="/api/{version}/docs",
    redoc_url="/api/{version}/redoc",
    openapi_url="/api/{version}/openapi.json",
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)


@app.get("/")
async def root():
    return {"message": "ResolveQuay API is running"}
