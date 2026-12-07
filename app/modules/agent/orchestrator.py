from app.modules.agent.graph import build_agent_graph
from app.modules.agent.state import AgentState
from app.modules.agent.chat_service import ChatService


class AgentOrchestrator:

    def __init__(self, chat_service: ChatService):
        self.graph = build_agent_graph(chat_service)

    async def process_message(self, message: str) -> str:

        initial_state: AgentState = {
            "user_message": message,
            "response": "",
        }

        result = await self.graph.ainvoke(initial_state)

        return result["response"]