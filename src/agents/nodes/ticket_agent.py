from langchain_core.messages import SystemMessage, AIMessage

from src.agents.state import AgentState
from src.agents.prompts import TICKET_AGENT_PROMPT
from src.tools.ticket_tools import create_ticket, track_ticket, update_ticket, query_tickets
from src.agents.nodes.utils import llm, call_tools

def ticket_node(state: AgentState) -> AgentState:
    """
    Ticket Agent: Manages IT support tickets.
    
    Uses tools: create_ticket, track_ticket, update_ticket, query_tickets
    """
    messages = state["messages"]
    
    # Bind tools to LLM
    tools = [create_ticket, track_ticket, update_ticket, query_tickets]
    llm_with_tools = llm.bind_tools(tools)
    
    # Add system prompt
    agent_messages = [SystemMessage(content=TICKET_AGENT_PROMPT)] + messages
    
    # Invoke LLM
    response = llm_with_tools.invoke(agent_messages)
    
    # Check if tool calls are needed
    if response.tool_calls:
        # Call tools
        available_tools = {
            "create_ticket": create_ticket,
            "track_ticket": track_ticket,
            "update_ticket": update_ticket,
            "query_tickets": query_tickets
        }
        tool_messages = call_tools(response.tool_calls, available_tools, state)
        
        # Sanitize response (remove state from tool_calls args)
        sanitized_response = AIMessage(
            content=response.content,
            tool_calls=[{"name": tc["name"], "args": {k: v for k, v in tc["args"].items() if k != "state"}, "id": tc["id"]} for tc in response.tool_calls]
        )
        new_messages = messages + [sanitized_response] + tool_messages
        
        # Get final response after tool use
        final_response = llm.invoke([SystemMessage(content=TICKET_AGENT_PROMPT)] + new_messages)
        new_messages = new_messages + [final_response]
    else:
        # No tools needed, use direct response
        new_messages = messages + [response]
    
    return {
        **state,
        "messages": new_messages,
        "current_agent": "Ticket_Agent",
        "next_action": "END"
    }

