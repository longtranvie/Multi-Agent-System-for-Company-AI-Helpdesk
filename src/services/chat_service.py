"""
Chat Service - Backend Business Logic Contract

This service acts as the interface between the API layer and the LangGraph workflow.
The API should call this service; do not redesign agent logic here.
"""

import uuid
from typing import Optional, Dict, Any, List
from langchain_core.messages import HumanMessage, AIMessage
from sqlalchemy.orm import Session

from src.agents.workflow import graph
from src.services.database import SessionLocal, Conversation, Message, User, MessageRole


class ChatService:
    """
    Central service for managing chat interactions with the multi-agent system.
    """
    
    @staticmethod
    def send_message(
        user_id: str,
        conversation_id: Optional[str],
        message: str,
        email: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send a message to the multi-agent system and get a response.
        
        Args:
            user_id: User identifier
            conversation_id: Optional conversation ID (creates new if None)
            message: User's message
            email: User's email for context injection
            
        Returns:
            Dict with conversation_id, response, and agent info
        """
        db = SessionLocal()
        try:
            # Create or get conversation
            conversation = None
            if conversation_id:
                # Try to get existing conversation
                conversation = db.query(Conversation).filter_by(
                    conversation_id=conversation_id
                ).first()
            
            if not conversation:
                # Create new conversation (either no ID provided or ID not found)
                if not conversation_id:
                    conversation_id = str(uuid.uuid4())
                    
                conversation = Conversation(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    email=email
                )
                db.add(conversation)
                db.commit()
            
            # Save user message to database
            user_msg = Message(
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=message
            )
            db.add(user_msg)
            db.commit()
            
            # Prepare state for graph
            config = {"configurable": {"thread_id": conversation_id}}
            
            initial_state = {
                "messages": [HumanMessage(content=message)],
                "user_id": user_id,
                "conversation_id": conversation_id,
                "email": email,
                "current_agent": None,
                "next_action": None,
                "pending_confirmation": None
            }
            
            # Invoke graph
            result = graph.invoke(initial_state, config=config)
            
            # Extract response
            agent_messages = result.get("messages", [])
            if agent_messages:
                # Get last AI message
                ai_messages = [msg for msg in agent_messages if isinstance(msg, AIMessage)]
                if ai_messages:
                    response_content = ai_messages[-1].content
                else:
                    response_content = "I'm processing your request..."
            else:
                response_content = "I'm here to help! How can I assist you today?"
            
            # Save assistant message to database
            assistant_msg = Message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=response_content
            )
            db.add(assistant_msg)
            db.commit()
            
            return {
                "conversation_id": conversation_id,
                "response": response_content,
                "current_agent": result.get("current_agent"),
                "status": "success"
            }
            
        except Exception as e:
            db.rollback()
            return {
                "conversation_id": conversation_id,
                "response": f"An error occurred: {str(e)}",
                "status": "error",
                "error": str(e)
            }
        finally:
            db.close()

    @staticmethod
    def get_user_conversations(user_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve all conversations for a specific user, including the first message as title.
        
        Args:
            user_id: User identifier
            
        Returns:
            List of conversation summaries
        """
        db = SessionLocal()
        try:
            # Get all conversations for user, newest first
            conversations = db.query(Conversation).filter(
                Conversation.user_id == user_id
            ).order_by(Conversation.updated_at.desc()).all()
            
            results = []
            for conv in conversations:
                # Get the first user message to use as title
                first_msg = db.query(Message).filter(
                    Message.conversation_id == conv.conversation_id,
                    Message.role == MessageRole.USER
                ).order_by(Message.timestamp.asc()).first()
                
                title = first_msg.content[:50] + "..." if first_msg else "New Conversation"
                
                results.append({
                    "conversation_id": conv.conversation_id,
                    "title": title,
                    "created_at": conv.created_at.isoformat(),
                    "updated_at": conv.updated_at.isoformat()
                })
                
            return results
            
        finally:
            db.close()
    
    @staticmethod
    def get_history(user_id: str, conversation_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve chat history for a user or specific conversation.
        
        Args:
            user_id: User identifier
            conversation_id: Optional conversation ID
            
        Returns:
            List of messages with role and content
        """
        db = SessionLocal()
        try:
            if conversation_id:
                # Get messages for specific conversation
                messages = db.query(Message).join(Conversation).filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.user_id == user_id
                ).order_by(Message.timestamp).all()
            else:
                # Get all messages for user's conversations
                messages = db.query(Message).join(Conversation).filter(
                    Conversation.user_id == user_id
                ).order_by(Message.timestamp.desc()).limit(100).all()
            
            return [
                {
                    "role": msg.role.value,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat()
                }
                for msg in messages
            ]
            
        finally:
            db.close()
    
    @staticmethod
    def reset_conversation(user_id: str, conversation_id: str) -> Dict[str, str]:
        """
        Reset a conversation by deleting its messages.
        
        Args:
            user_id: User identifier
            conversation_id: Conversation to reset
            
        Returns:
            Status message
        """
        db = SessionLocal()
        try:
            conversation = db.query(Conversation).filter_by(
                conversation_id=conversation_id,
                user_id=user_id
            ).first()
            
            if not conversation:
                return {"status": "error", "message": "Conversation not found"}
            
            # Delete all messages
            db.query(Message).filter_by(conversation_id=conversation_id).delete()
            db.commit()
            
            return {"status": "success", "message": "Conversation reset"}
            
        except Exception as e:
            db.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            db.close()
    
    @staticmethod
    def delete_conversation(user_id: str, conversation_id: str) -> Dict[str, str]:
        """
        Delete a conversation and all its messages.
        
        Args:
            user_id: User identifier
            conversation_id: Conversation to delete
            
        Returns:
            Status message
        """
        db = SessionLocal()
        try:
            conversation = db.query(Conversation).filter_by(
                conversation_id=conversation_id,
                user_id=user_id
            ).first()
            
            if not conversation:
                return {"status": "error", "message": "Conversation not found"}
            
            # Delete all messages
            db.query(Message).filter_by(conversation_id=conversation_id).delete()
            
            # Delete conversation
            db.delete(conversation)
            db.commit()
            
            return {"status": "success", "message": "Conversation deleted"}
            
        except Exception as e:
            db.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            db.close()
    
    @staticmethod
    def confirm_action(conversation_id: str, confirmed: bool) -> Dict[str, str]:
        """
        Handle HITL confirmation for pending actions.
        
        Args:
            conversation_id: Conversation with pending confirmation
            confirmed: User's confirmation decision
            
        Returns:
            Status and result
        """
        # TODO: Implement HITL confirmation logic
        # This would resume the graph execution after confirmation
        # For now, return a placeholder
        
        if confirmed:
            return {
                "status": "success",
                "message": "Action confirmed and executed"
            }
        else:
            return {
                "status": "canceled",
                "message": "Action canceled by user"
            }
