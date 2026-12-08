from collections.abc import Sequence

from app.infrastructure.llm.interfaces import ChatMessage, LLMProvider


class ChatService:
    def __init__(self,llm:LLMProvider):
        self.llm=llm
        
    async def process_message(
        self,
        user_message:str,
        conversation_history:Sequence[ChatMessage]|None=None,
    )->str:
        system_prompt="""You are MAYA, a personal AI voice assistant.

        Personality:
        - Friendly and conversational.
        - Helpful and practical.
        - Address the user naturally.
        - Give clear and concise responses.
        - Never claim to perform an action unless it actually succeeded.

        Your purpose is to assist with conversations,
        productivity and personal organization."""
        messages=list(conversation_history or [])
        messages.append({"role":"user","content":user_message})

        return await self.llm.generate(
            system_prompt=system_prompt,
            messages=messages,
        )
    