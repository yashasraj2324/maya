from langgraph.graph import START,END,StateGraph

from app.modules.agent.chat_service import ChatService
from app.modules.agent.nodes import AgentNodes
from app.modules.agent.state import AgentState

def build_agent_graph(chat_service: ChatService):
    nodes=AgentNodes(chat_service)
    builder=StateGraph(AgentState)
    
    builder.add_node(
        "generate_response",
        nodes.generate_response,
    )
    builder.add_edge(
        START,
        "generate_response",
    )

    builder.add_edge(
        "generate_response",
        END,
    )

    return builder.compile()
    