"""
CLI Tester for Multi-Agent System

Interactive command-line interface for testing the graph directly without server.
Useful for debugging and development.
"""

import os
import uuid
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from src.services.database import init_db, SessionLocal, User
from src.agents.workflow import graph

# Load environment variables
load_dotenv()


def initialize():
    """Initialize database and create test user"""
    print("🔧 Initializing database...")
    init_db()
    
    # Create test user
    db = SessionLocal()
    try:
        test_email = "test@fpt.com"
        existing_user = db.query(User).filter_by(email=test_email).first()
        
        if not existing_user:
            test_user = User(
                user_id=str(uuid.uuid4()),
                email=test_email
            )
            db.add(test_user)
            db.commit()
            print(f"✅ Created test user: {test_email}")
            return test_user.user_id
        else:
            print(f"✅ Using existing test user: {test_email}")
            return existing_user.user_id
    finally:
        db.close()


def main():
    """Main CLI loop"""
    print("""
╔══════════════════════════════════════════════════════════╗
║   Multi-Agent Hierarchical System - CLI Tester          ║
║   FPT Customer Support Chatbot                           ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    # Initialize
    user_id = initialize()
    conversation_id = str(uuid.uuid4())
    
    print(f"\n👤 User ID: {user_id}")
    print(f"💬 Conversation ID: {conversation_id}")
    print("\n" + "="*60)
    print("Type your message (or 'quit' to exit, 'reset' for new conversation)")
    print("="*60 + "\n")
    
    # Graph config for persistence
    config = {"configurable": {"thread_id": conversation_id}}
    
    while True:
        try:
            # Get user input
            user_input = input("\n🧑 You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!\n")
                break
            
            if user_input.lower() == 'reset':
                conversation_id = str(uuid.uuid4())
                config = {"configurable": {"thread_id": conversation_id}}
                print(f"\n🔄 New conversation started: {conversation_id}\n")
                continue
            
            # Prepare state
            state = {
                "messages": [HumanMessage(content=user_input)],
                "user_id": user_id,
                "conversation_id": conversation_id,
                "email": "test@fpt.com",
                "current_agent": None,
                "next_action": None,
                "pending_confirmation": None
            }
            
            print("\n🤔 Processing...")
            
            # Invoke graph
            result = graph.invoke(state, config=config)
            
            # Extract and display response
            messages = result.get("messages", [])
            current_agent = result.get("current_agent", "Unknown")
            
            # Get last AI message
            ai_messages = [msg for msg in messages if hasattr(msg, 'type') and msg.type == 'ai']
            
            if ai_messages:
                response = ai_messages[-1].content
            else:
                response = "No response generated."
            
            print(f"\n🤖 Assistant ({current_agent}): {response}")
            
        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
