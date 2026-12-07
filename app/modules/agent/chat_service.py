from app.infrastructure.llm.interfaces import LLMProvider


class ChatService:
    def __init__(self,llm:LLMProvider):
        self.llm=llm
        
    async def process_message(self,message:str)->str:
        system_prompt="""You are MAYA, a personal AI voice assistant.

        Personality:
        - Friendly and conversational.
        - Helpful and practical.
        - Address the user naturally.
        - Give clear and concise responses.
        - Never claim to perform an action unless it actually succeeded.

        Your purpose is to assist with conversations,
        productivity and personal organization."""
        return await self.llm.generate(
            system_prompt=system_prompt,
            user_message=message,
        )
    