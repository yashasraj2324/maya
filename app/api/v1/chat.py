from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.dependencies import get_current_user
from app.infrastructure.llm.dependencies import get_llm_provider
from app.infrastructure.llm.interfaces import LLMProvider
from app.modules.agent.chat_service import ChatService
from app.modules.agent.schemas import ChatRequest, ChatResponse
from app.modules.users.models import User

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    llm: LLMProvider = Depends(get_llm_provider),
):
    service = ChatService(llm)

    try:
        answer = await service.process_message(data.message)

        return ChatResponse(
            message=data.message,
            response=answer,
        )

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="MAYA could not get a response from its AI provider.",
        )