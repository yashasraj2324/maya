from fastapi import Request

from app.modules.agent.orchestrator import AgentOrchestrator


def get_agent_orchestrator(
    request: Request,
) -> AgentOrchestrator:

    return request.app.state.agent_orchestrator