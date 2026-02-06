from typing import List
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI
from src.agents.state import AgentState

# Initialize LLM shared across agents
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def call_tools(tool_calls: List[dict], available_tools: dict, state: AgentState) -> List[ToolMessage]:
    """
    Execute tool calls and return tool messages.
    
    Args:
        tool_calls: List of tool calls from LLM
        available_tools: Dict mapping tool names to tool functions
        state: Current agent state for context injection
        
    Returns:
        List of ToolMessage objects with tool results
    """
    tool_messages = []
    
    for tool_call in tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        
        if tool_name in available_tools:
            tool_func = available_tools[tool_name]
            
            # Only add state for tools that need context injection
            # (ticket and booking tools need email from state)
            # Only add state for tools that need context injection
            # (ticket and booking tools need email from state)
            # RAG, search tools don't need state and fail with JSON serialization
            needs_state = tool_name in [
                "create_ticket", "track_ticket", "update_ticket", "query_tickets",
                "book_room", "track_booking", "update_booking", "cancel_booking", "query_bookings"
            ]
            
            if needs_state:
                tool_args["state"] = state
            
            try:
                # Call tool
                result = tool_func.invoke(tool_args)
                
                # Create tool message
                tool_messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"],
                        name=tool_name
                    )
                )
            except Exception as e:
                # Handle tool errors
                tool_messages.append(
                    ToolMessage(
                        content=f"Error: {str(e)}",
                        tool_call_id=tool_call["id"],
                        name=tool_name,
                        status="error"
                    )
                )
        else:
            tool_messages.append(
                ToolMessage(
                    content=f"Error: Tool '{tool_name}' not found",
                    tool_call_id=tool_call["id"],
                    name=tool_name,
                    status="error"
                )
            )
    
    return tool_messages
