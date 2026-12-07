from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.api.router import api_router
from app.infrastructure.llm.openai_adapter import OpenAIAdapter


@asynccontextmanager
async def lifespan(app: FastAPI):
    provider = OpenAIAdapter()
    app.state.llm_provider = provider

    yield

    await provider.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to MAYA",
        "status": "running",
    }