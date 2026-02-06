"""
Context Injection Utilities

Helper functions for auto-injecting context (email) into tool calls.
"""

from typing import Dict, Any, Optional


def inject_email(tool_input: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Auto-fills email field in tool input if missing.
    
    Args:
        tool_input: The tool's input parameters
        state: The current agent state containing context
        
    Returns:
        Updated tool_input with email injected if available
    """
    # If email not in tool_input but available in state, inject it
    if "email" not in tool_input or tool_input.get("email") is None:
        state_email = state.get("email")
        if state_email:
            tool_input["email"] = state_email
    
    return tool_input


def update_context(state: Dict[str, Any], email: Optional[str]) -> Dict[str, Any]:
    """
    Updates email in state context.
    
    Args:
        state: The current agent state
        email: Email to store in context
        
    Returns:
        Updated state with email stored
    """
    if email:
        state["email"] = email
    
    return state
