from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.modules.agent.dependencies import (
    get_agent_orchestrator,
    get_context_manager,
)
from app.modules.agent.orchestrator import AgentOrchestrator
from app.modules.agent.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationOut,
    MessageOut,
)
from app.modules.conversations.context.context_manager import ContextManager
from app.modules.conversations.service import ConversationService
from app.modules.users.models import User

router = APIRouter()

NOT_FOUND = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="Conversation not found",
)


def get_conversation_service(
    session: AsyncSession = Depends(get_db),
    agent: AgentOrchestrator = Depends(get_agent_orchestrator),
    context_manager: ContextManager = Depends(get_context_manager),
) -> ConversationService:
    return ConversationService(session, agent, context_manager)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return await service.chat(
            user_id=current_user.id,
            message=data.message,
            conversation_id=data.conversation_id,
        )
    except ValueError:
        raise NOT_FOUND
    except RuntimeError:
        # LLM provider failures; other errors fall through to a 500.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="MAYA's AI service is temporarily unavailable.",
        )


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    return await service.list_conversations(current_user.id)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageOut],
)
async def get_conversation_messages(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return await service.get_messages(current_user.id, conversation_id)
    except ValueError:
        raise NOT_FOUND


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        await service.delete_conversation(current_user.id, conversation_id)
    except ValueError:
        raise NOT_FOUND
    return Response(status_code=status.HTTP_204_NO_CONTENT)
