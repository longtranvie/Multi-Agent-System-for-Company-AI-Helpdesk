from langchain_core.messages import SystemMessage, AIMessage

from src.agents.state import AgentState
from src.agents.prompts import IT_AGENT_PROMPT
from src.tools.search_tool import tavily_search
from src.agents.nodes.utils import llm, call_tools

def it_node(state: AgentState) -> AgentState:
    """
    IT Agent: Provides IT troubleshooting guidance using web search.
    
    Uses tool: tavily_search
    """
    messages = state["messages"]
    
    # Bind tools to LLM
    llm_with_tools = llm.bind_tools([tavily_search])
    
    # Add system prompt
    agent_messages = [SystemMessage(content=IT_AGENT_PROMPT)] + messages
    
    # Invoke LLM
    response = llm_with_tools.invoke(agent_messages)
    
    # Check if tool calls are needed
    if response.tool_calls:
        # Call tools
        available_tools = {"tavily_search": tavily_search}
        tool_messages = call_tools(response.tool_calls, available_tools, state)
        
        # Sanitize response (remove state from tool_calls args)
        sanitized_response = AIMessage(
            content=response.content,
            tool_calls=[{"name": tc["name"], "args": {k: v for k, v in tc["args"].items() if k != "state"}, "id": tc["id"]} for tc in response.tool_calls]
        )
        new_messages = messages + [sanitized_response] + tool_messages
        
        # Get final response after tool use
        final_response = llm.invoke([SystemMessage(content=IT_AGENT_PROMPT)] + new_messages)
        new_messages = new_messages + [final_response]
    else:
        # No tools needed, use direct response
        new_messages = messages + [response]
    
    return {
        **state,
        "messages": new_messages,
        "current_agent": "IT_Agent",
        "next_action": "END"
    }
