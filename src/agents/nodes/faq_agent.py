from typing import Literal
from langchain_core.messages import SystemMessage, AIMessage

from src.agents.state import AgentState
from src.agents.prompts import FAQ_AGENT_PROMPT
from src.tools.rag_tool import search_fpt_policy
from src.agents.nodes.utils import llm, call_tools

def faq_node(state: AgentState) -> AgentState:
    """
    FAQ Agent: Answers questions about FPT policies using RAG.
    
    Uses tool: search_fpt_policy
    """
    messages = state["messages"]
    
    # Bind tools to LLM
    llm_with_tools = llm.bind_tools([search_fpt_policy])
    
    # Add system prompt
    agent_messages = [SystemMessage(content=FAQ_AGENT_PROMPT)] + messages
    
    # Invoke LLM
    response = llm_with_tools.invoke(agent_messages)
    
    # Check if tool calls are needed
    if response.tool_calls:
        # Call tools
        available_tools = {"search_fpt_policy": search_fpt_policy}
        tool_messages = call_tools(response.tool_calls, available_tools, state)
        
        # Sanitize response tool_calls (remove state from args to avoid JSON serialization error)
        sanitized_response = AIMessage(
            content=response.content,
            tool_calls=[{"name": tc["name"], "args": {k: v for k, v in tc["args"].items() if k != "state"}, "id": tc["id"]} for tc in response.tool_calls]
        )
        
        new_messages = messages + [sanitized_response] + tool_messages
        
        # Check if we should escalate to IT Agent (if docs not found)
        # Note: We check the tool output in tool_messages
        if any("NO_RELEVANT_DOCS_FOUND" in msg.content for msg in tool_messages):
            # Escalation (Fast Path): Don't finalize, just hand off
            transition_msg = AIMessage(content="I couldn't find this information in the internal policies. Let me check external resources for you...")
            new_messages = new_messages + [transition_msg]
            next_node = "IT_Agent"
        else:
            # Generate final answer from tool output
            final_response = llm.invoke([SystemMessage(content=FAQ_AGENT_PROMPT)] + new_messages)
            
            # Escalation (Slow Path): LLM read docs and found nothing relevant
            if "SEARCH_FAILED_ESCALATE" in final_response.content:
                 transition_msg = AIMessage(content="I checked our internal documents, but couldn't find the answer. Escalating to external search...")
                 new_messages = new_messages + [transition_msg]
                 next_node = "IT_Agent"
            else:
                new_messages = new_messages + [final_response]
                next_node = "END"
            
    else:
        # No tools needed, use direct response
        new_messages = messages + [response]
        next_node = "END"
    
    return {
        **state,
        "messages": new_messages,
        "current_agent": "FAQ_Agent",
        "next_action": next_node
    }

def route_faq(state: AgentState) -> Literal["IT_Agent", "__end__"]:
    """
    Routes from FAQ Agent.
    If next_action is IT_Agent, goes there.
    Otherwise END.
    """
    next_action = state.get("next_action", "END")
    
    if next_action == "IT_Agent":
        return "IT_Agent"
    
    return "__end__"
