from typing import Optional
from langchain_core.tools import tool
from datetime import datetime

from src.services.database import SessionLocal, Ticket, TicketStatus
from sqlalchemy import func
from src.utils.context import inject_email


@tool
def create_ticket(
    content: str,
    description: str,
    customer_name: Optional[str] = None,
    customer_phone: Optional[str] = None,
    email: Optional[str] = None,
    state: Optional[dict] = None
) -> str:
    """
    Create a new IT support ticket.
    
    Args:
        content: Brief title/summary of the issue (required)
        description: Detailed description of the problem (required)
        customer_name: Name of the customer (optional)
        customer_phone: Phone number (optional)
        email: Email address (optional, auto-injected from context)
        state: Agent state for context injection
        
    Returns:
        Success message with ticket_id
        
    Note: This tool requires HITL confirmation before execution.
    Email is automatically injected from user context if not provided.
    """
    db = SessionLocal()
    try:
        # Auto-inject email from state if available
        tool_input = {
            "content": content,
            "description": description,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "email": email
        }
        if state:
            tool_input = inject_email(tool_input, state)
        
        # Create ticket
        ticket = Ticket(
            content=tool_input["content"],
            description=tool_input["description"],
            customer_name=tool_input.get("customer_name"),
            customer_phone=tool_input.get("customer_phone"),
            email=tool_input.get("email"),
            user_id=state.get("user_id") if state else None,
            status=TicketStatus.PENDING
        )
        
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        
        return f"Ticket created successfully!\n\nTicket ID: {ticket.ticket_id}\nStatus: {ticket.status.value}\nContent: {ticket.content}\n\nWe will review your ticket and get back to you soon."
        
    except Exception as e:
        db.rollback()
        return f"Error creating ticket: {str(e)}"
    finally:
        db.close()


@tool
def track_ticket(ticket_id: str) -> str:
    """
    Track the status of an existing support ticket.
    
    Args:
        ticket_id: The ID of the ticket to track
        
    Returns:
        Ticket details including status and information
    """
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            return f"Ticket not found with ID: {ticket_id}"
        
        return f"""Ticket Details:

Ticket ID: {ticket.ticket_id}
Status: {ticket.status.value}
Content: {ticket.content}
Description: {ticket.description}
Customer Name: {ticket.customer_name or 'N/A'}
Customer Phone: {ticket.customer_phone or 'N/A'}
Email: {ticket.email or 'N/A'}
Created: {ticket.created_at.strftime('%Y-%m-%d %H:%M')}
Last Updated: {ticket.updated_at.strftime('%Y-%m-%d %H:%M')}
"""
        
    except Exception as e:
        return f"Error tracking ticket: {str(e)}"
    finally:
        db.close()


@tool
def update_ticket(
    ticket_id: str,
    content: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    customer_name: Optional[str] = None,
    customer_phone: Optional[str] = None,
    email: Optional[str] = None,
    state: Optional[dict] = None
) -> str:
    """
    Update an existing support ticket.
    
    Args:
        ticket_id: The ID of the ticket to update (required)
        content: New content/title (optional)
        description: New description (optional)
        status: New status (optional): Pending, Resolving, Canceled, Finished
        customer_name: Updated name (optional)
        customer_phone: Updated phone (optional)
        email: Updated email (optional, auto-injected from context)
        state: Agent state for context injection
        
    Returns:
        Success or error message
        
    Note: This tool requires HITL confirmation before execution.
    Cannot update tickets with status "Finished" or "Canceled".
    """
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            return f"Ticket not found with ID: {ticket_id}"
        
        # Validation: Cannot update finished or canceled tickets
        if ticket.status in [TicketStatus.FINISHED, TicketStatus.CANCELED]:
            return f"Cannot update ticket with status '{ticket.status.value}'. Only Pending or Resolving tickets can be updated."
        
        # Auto-inject email if being updated
        tool_input = {
            "content": content,
            "description": description,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "email": email
        }
        if state and email is not None:
            tool_input = inject_email(tool_input, state)
        
        # Update fields
        if tool_input.get("content"):
            ticket.content = tool_input["content"]
        if tool_input.get("description"):
            ticket.description = tool_input["description"]
        if status:
            try:
                ticket.status = TicketStatus(status)
            except ValueError:
                return f"Invalid status: {status}. Must be one of: Pending, Resolving, Canceled, Finished"
        if tool_input.get("customer_name"):
            ticket.customer_name = tool_input["customer_name"]
        if tool_input.get("customer_phone"):
            ticket.customer_phone = tool_input["customer_phone"]
        if tool_input.get("email"):
            ticket.email = tool_input["email"]
        
        ticket.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(ticket)
        
        return f"Ticket {ticket_id} updated successfully!\n\nNew Status: {ticket.status.value}\nUpdated: {ticket.updated_at.strftime('%Y-%m-%d %H:%M')}"
        
    except Exception as e:
        db.rollback()
        return f"Error updating ticket: {str(e)}"
    finally:
        db.close()
@tool
def query_tickets(
    email: Optional[str] = None,
    limit: int = 5,
    state: Optional[dict] = None
) -> str:
    """
    List support tickets created by a specific user (by email).
    
    Args:
        email: Email address to filter by (optional, auto-injected)
        limit: Number of tickets to return (default 5)
        state: Agent state for context injection
        
    Returns:
        List of tickets with brief details
    """
    db = SessionLocal()
    try:
        # 1. Try to filter by user_id
        user_id = state.get("user_id") if state else None
        
        # 2. Fallback to email
        target_email = email
        if state and not target_email:
            target_email = state.get("email")
            
        # Build Query
        query = db.query(Ticket)
        
        if user_id:
             query = query.filter(Ticket.user_id == user_id)
        elif target_email:
             query = query.filter(func.lower(Ticket.email) == target_email.lower())
        else:
            return "❌ Error: Could not identify user. Please provide email."

        tickets = query.order_by(Ticket.created_at.desc()).limit(limit).all()
        
        if not tickets:
            return f"ℹ️ No tickets found for account."
            
        result = f"📋 **Tickets for {target_email}:**\n\n"
        for t in tickets:
            result += f"🔹 **#{t.ticket_id[:8]}...** | {t.status.value}\n   *Subject*: {t.content}\n   *Created*: {t.created_at.strftime('%Y-%m-%d')}\n\n"
            
        return result
        
    except Exception as e:
        return f"❌ Error querying tickets: {str(e)}"
    finally:
        db.close()
