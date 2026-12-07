from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.dependencies import get_current_user
from app.modules.agent.dependencies import get_agent_orchestrator
from app.modules.agent.orchestrator import AgentOrchestrator
from app.modules.agent.schemas import ChatRequest, ChatResponse
from app.modules.users.models import User

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    agent: AgentOrchestrator = Depends(get_agent_orchestrator),
):

    try:
        answer = await agent.process_message(data.message)

        return ChatResponse(
            message=data.message,
            response=answer,
        )

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="MAYA's AI service is temporarily unavailable.",
        )