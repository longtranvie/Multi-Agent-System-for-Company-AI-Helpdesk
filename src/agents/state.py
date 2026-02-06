"""
Agent State Definition for Multi-Agent Hierarchical System
"""

from typing import TypedDict, Annotated, Sequence, Optional, Any
from langgraph.graph import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    """
    State schema for the multi-agent graph.
    
    Fields:
        messages: List of conversation messages (uses add_messages reducer)
        current_agent: Which agent is currently active
        user_id: User identifier from authentication
        conversation_id: Conversation identifier for persistence
        email: User email for context injection (nullable)
        next_action: Routing decision from supervisor
        pending_confirmation: HITL confirmation data (nullable)
    """
    # Message history with reducer
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # Agent routing
    current_agent: Optional[str]
    next_action: Optional[str]
    
    # User context
    user_id: str
    conversation_id: str
    email: Optional[str]
    
    # HITL confirmation
    pending_confirmation: Optional[dict[str, Any]]
