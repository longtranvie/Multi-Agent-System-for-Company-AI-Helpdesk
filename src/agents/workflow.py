"""
Multi-Agent Hierarchical Workflow

Composes the graph with supervisor routing to specialist agents.
Includes HITL confirmation and SQLite persistence.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

from src.agents.state import AgentState
from src.agents.nodes import (
    supervisor_node,
    faq_node,
    ticket_node,
    booking_node,
    it_node,
    hitl_confirmation_node,
    route_supervisor,
    route_faq,
    semantic_router_node,
    general_chat_node,
    refusal_node,
    route_semantic
)


def create_workflow():
    """
    Creates the multi-agent hierarchical workflow with 2-layer routing.
    
    Graph Structure:
        START → semantic_router {
            GREETING → general_chat → END
            OUT_OF_SCOPE → refusal → END
            TASK → supervisor
        }
        
        supervisor → {FAQ_Agent, Ticket_Agent, IT_Agent, Booking_Agent, END}
        ...
    """
    # Create workflow
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("semantic_router", semantic_router_node)
    workflow.add_node("general_chat", general_chat_node)
    workflow.add_node("refusal", refusal_node)
    
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("FAQ_Agent", faq_node)
    workflow.add_node("Ticket_Agent", ticket_node)
    workflow.add_node("IT_Agent", it_node)
    workflow.add_node("Booking_Agent", booking_node)
    workflow.add_node("HITL_Confirmation", hitl_confirmation_node)
    
    # Set entry point
    workflow.set_entry_point("semantic_router")
    
    # Layer 1: Semantic Routing
    workflow.add_conditional_edges(
        "semantic_router",
        route_semantic,
        {
            "general_chat": "general_chat",
            "refusal": "refusal",
            "supervisor": "supervisor"
        }
    )
    
    # Terminal nodes for non-tasks
    workflow.add_edge("general_chat", END)
    workflow.add_edge("refusal", END)
    
    # Layer 2: Functional Supervisor Routing
    workflow.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "FAQ_Agent": "FAQ_Agent",
            "Ticket_Agent": "Ticket_Agent",
            "IT_Agent": "IT_Agent",
            "Booking_Agent": "Booking_Agent",
            "__end__": END
        }
    )
    
    # FAQ Agent can escalate to IT Agent if info not found
    workflow.add_conditional_edges(
        "FAQ_Agent",
        route_faq,
        {
            "IT_Agent": "IT_Agent",
            "__end__": END
        }
    )
    
    # Other agents go directly to END
    workflow.add_edge("IT_Agent", END)
    workflow.add_edge("Ticket_Agent", END)
    workflow.add_edge("Booking_Agent", END)
    
    # HITL confirmation goes to END (for future use)
    workflow.add_edge("HITL_Confirmation", END)
    
    # Create SQLite checkpointer for persistence (LangGraph 2026 syntax)
    # Ensure data directory exists
    os.makedirs("./data", exist_ok=True)
    
    # Create SQLite connection
    conn = sqlite3.connect("./data/checkpoints.db", check_same_thread=False)
    
    # Create checkpointer with connection
    memory = SqliteSaver(conn)
    
    # Compile workflow with checkpointer
    app = workflow.compile(checkpointer=memory)
    
    return app


# Create and export the compiled graph
graph = create_workflow()
