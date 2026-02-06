from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.state import AgentState
from src.agents.nodes.utils import llm
from src.agents.prompts import SCENARIOS, REFUSAL_PROMPT, GREETING_PROMPT

# --- Data Models ---

class RouterClassification(BaseModel):
    """Classify the user intent."""
    category: Literal["GREETING", "OUT_OF_SCOPE", "TASK"] = Field(
        description="The category of the user's input."
    )

# --- Nodes ---

def semantic_router_node(state: AgentState) -> AgentState:
    """
    Classifies the user input to decide the workflow path.
    """
    messages = state["messages"]
    
    # Use the structured LLM for classification
    structured_router = llm.with_structured_output(RouterClassification)
    
    # Construct prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", SCENARIOS),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | structured_router
    
    try:
        result = chain.invoke({"messages": messages})
        category = result.category
    except Exception:
        # Fallback to TASK if classification fails
        category = "TASK"
        
    return {
        **state,
        "next_action": category
    }

def general_chat_node(state: AgentState) -> AgentState:
    """
    Handles greetings and simple social interactions.
    """
    messages = state["messages"]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", GREETING_PROMPT),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"messages": messages})
    
    return {
        **state,
        "messages": [response],
        "current_agent": "General_Chat"
    }

def refusal_node(state: AgentState) -> AgentState:
    """
    Handles out-of-scope and adversarial inputs strictly.
    """
    messages = state["messages"]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", REFUSAL_PROMPT),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"messages": messages})
    
    return {
        **state,
        "messages": [response],
        "current_agent": "Security_Guard"
    }

def route_semantic(state: AgentState) -> Literal["general_chat", "refusal", "supervisor"]:
    """
    Router edge function based on the semantic classification.
    """
    classification = state.get("next_action", "TASK")
    
    if classification == "GREETING":
        return "general_chat"
    elif classification == "OUT_OF_SCOPE":
        return "refusal"
    else:
        return "supervisor"
