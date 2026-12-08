from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.llm.interfaces import ChatMessage
from app.modules.conversations.models import Conversations, Message, utc_now
from app.modules.conversations.repository import ConversationRepository
from app.modules.agent.orchestrator import AgentOrchestrator
from app.modules.conversations.context.context_manager import ContextManager

# Upper bound on rows loaded per request; the ContextManager trims by tokens.
HISTORY_FETCH_LIMIT = 51


class ConversationService:
    def __init__(
        self,
        session: AsyncSession,
        agent: AgentOrchestrator,
        context_manager: ContextManager,
    ):
        self.session = session
        self.repository = ConversationRepository(session)
        self.agent = agent
        self.context_manager = context_manager

    async def chat(
        self,
        user_id: UUID,
        message: str,
        conversation_id: UUID | None = None
    ) -> dict:
        try:
            # Create a new conversation or verify ownership.
            if conversation_id is None:
                title = message[:60].strip() or "New conversation"
                conversation = await self.repository.create(user_id, title)
                conversation_id = conversation.id
            else:
                conversation = await self.repository.get_owned(
                    conversation_id, user_id
                )
                if conversation is None:
                    raise ValueError("Conversation not found")

            # Persist the user's message first.
            await self.repository.add_message(
                conversation_id, "user", message
            )
            await self.session.commit()

            # Load a window of recent messages plus the newly saved one,
            # then let the token budget decide how much history to keep.
            recent = await self.repository.get_recent_messages(
                conversation_id, limit=HISTORY_FETCH_LIMIT
            )
            history = self.context_manager.build_context(
                [
                    ChatMessage(role=item.role, content=item.content)
                    for item in recent[:-1]
                ]
            )

            # Generate the response through LangGraph.
            answer = await self.agent.process_message(
                message,
                conversation_history=history
            )

            # Persist MAYA's response.
            await self.repository.add_message(
                conversation_id, "assistant", answer
            )
            conversation.updated_at = utc_now()
            await self.session.commit()

            return {
                "conversation_id": conversation_id,
                "response": answer
            }

        except Exception:
            await self.session.rollback()
            raise

    async def list_conversations(self, user_id: UUID) -> list[Conversations]:
        return await self.repository.list_for_user(user_id)

    async def get_messages(
        self, user_id: UUID, conversation_id: UUID
    ) -> list[Message]:
        await self._get_owned_or_raise(conversation_id, user_id)
        return await self.repository.get_messages(conversation_id)

    async def delete_conversation(
        self, user_id: UUID, conversation_id: UUID
    ) -> None:
        conversation = await self._get_owned_or_raise(
            conversation_id, user_id
        )
        await self.repository.delete(conversation)
        await self.session.commit()

    async def _get_owned_or_raise(
        self, conversation_id: UUID, user_id: UUID
    ) -> Conversations:
        conversation = await self.repository.get_owned(
            conversation_id, user_id
        )
        if conversation is None:
            raise ValueError("Conversation not found")
        return conversation
