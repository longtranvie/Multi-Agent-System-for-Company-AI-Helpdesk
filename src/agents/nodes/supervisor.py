from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage

from src.agents.state import AgentState
from src.agents.prompts import SUPERVISOR_PROMPT
from src.agents.nodes.utils import llm

class RouteResponse(BaseModel):
    """Respond with the name of the agent that should act next."""
    reasoning: str = Field(description="Brief explanation of why this agent is being selected based on the user's request and context.")
    next: Literal["FAQ_Agent", "Ticket_Agent", "IT_Agent", "Booking_Agent", "END"] = Field(
        description="The next agent to route to. Default to FAQ_Agent for general questions."
    )

def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor Agent: Analyzes user intent and routes to appropriate specialist agent.
    
    Returns routing decision: FAQ_Agent, Ticket_Agent, IT_Agent, Booking_Agent, or END
    """
    messages = state["messages"]
    
    # Create supervisor prompt with routing instructions
    system_msg = SystemMessage(content=SUPERVISOR_PROMPT)
    
    # helper for structured output
    structured_llm_router = llm.with_structured_output(RouteResponse)
    
    # Include ANY previous messages to give context 
    # (e.g., if user says "yes", we need to know what they are saying yes to)
    routing_messages = [system_msg] + messages
    
    try:
        response = structured_llm_router.invoke(routing_messages)
        route = response.next
    except Exception:
        # Fallback if structured output fails (rare)
        route = "FAQ_Agent"
    
    return {
        **state,
        "next_action": route,
        "current_agent": "supervisor"
    }

def route_supervisor(state: AgentState) -> Literal["FAQ_Agent", "Ticket_Agent", "IT_Agent", "Booking_Agent", "__end__"]:
    """
    Routes from supervisor to the appropriate agent based on next_action.
    """
    next_action = state.get("next_action", "END")
    
    if next_action == "END":
        return "__end__"
    
    # Map routing decisions to node names
    routing_map = {
        "FAQ_Agent": "FAQ_Agent",
        "Ticket_Agent": "Ticket_Agent",
        "IT_Agent": "IT_Agent",
        "Booking_Agent": "Booking_Agent"
    }
    
    return routing_map.get(next_action, "__end__")
