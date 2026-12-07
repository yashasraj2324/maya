from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.api.router import api_router
from app.infrastructure.llm.openai_adapter import OpenAIAdapter
from app.modules.agent.chat_service import ChatService
from app.modules.agent.orchestrator import AgentOrchestrator


@asynccontextmanager
async def lifespan(app: FastAPI):

    provider = OpenAIAdapter()

    chat_service = ChatService(provider)

    app.state.agent_orchestrator = AgentOrchestrator(
        chat_service
    )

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