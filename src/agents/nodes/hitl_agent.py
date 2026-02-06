from langchain_core.messages import AIMessage
from src.agents.state import AgentState

def hitl_confirmation_node(state: AgentState) -> AgentState:
    """
    HITL Confirmation Node: Interrupts execution to wait for user confirmation.
    
    This node is triggered before executing ticket/booking create/update/cancel operations.
    The graph will pause here and wait for user confirmation via /confirm endpoint.
    
    After confirmation, execution resumes and returns to the calling agent.
    """
    # This node primarily serves as an interrupt point in the graph
    # The actual confirmation logic is handled in the API endpoint
    
    # Store pending confirmation in state
    pending_action = state.get("pending_confirmation")
    
    if pending_action:
        # Add confirmation message to conversation
        confirmation_msg = AIMessage(
            content=f" Please confirm this action:\n\n{pending_action.get('description', 'Pending action')}\n\nReply 'confirm' to proceed or 'cancel' to abort."
        )
        
        return {
            **state,
            "messages": state["messages"] + [confirmation_msg],
            "current_agent": "HITL_Confirmation"
        }
    
    # No pending confirmation, continue
    return {
        **state,
        "current_agent": "HITL_Confirmation"
    }
