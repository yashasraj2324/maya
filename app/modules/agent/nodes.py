from app.modules.agent.state import AgentState
from app.modules.agent.chat_service import ChatService

class AgentNodes:
    def __init__(self,chat_service: ChatService):
        self.chat_service=chat_service
        
    async def generate_response(self,state: AgentState,) -> dict:
        answer=await self.chat_service.process_message(
            state['user_message'],
            conversation_history=state["conversation_history"]
        )
        return {
            "response":answer
        }
        