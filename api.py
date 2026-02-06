import uuid
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, FileResponse
from pydantic import BaseModel, EmailStr, validator
from sqlalchemy.orm import Session
from sqlalchemy import func
from pathlib import Path

from src.services.database import get_db, init_db, User, Conversation, Ticket, Booking
from src.services.chat_service import ChatService

# --- CONFIG & MODELS ---
app = FastAPI(title="Multi-Agent Chat")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LoginRequest(BaseModel):
    email: EmailStr
    @validator('email')
    def validate_fpt_email(cls, v):
        if not v.endswith('@fpt.com'): raise ValueError('Email must be from @fpt.com')
        return v

class ChatRequest(BaseModel):
    user_id: str
    message: str
    email: Optional[str] = None
    conversation_id: Optional[str] = None

class ConfirmationRequest(BaseModel):
    confirmed: bool

# --- EVENTS & STATIC ---
@app.on_event("startup")
async def startup():
    init_db()
    print("DB Initialized")

# --- ENDPOINTS ---
# (Keep all API endpoints here...)

@app.get("/health")
async def health():
    return {"status": "online"}

@app.post("/auth/login")
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    try:
        # Normalize email to lowercase
        email_lower = req.email.lower()
        msg = "Welcome back"

        # 1. Check for exact match first (Target User)
        user = db.query(User).filter(User.email == email_lower).first()
        
        # 2. Check for potential duplicate/legacy with mixed case
        # We look for any user with same lower-email
        legacy_matches = db.query(User).filter(func.lower(User.email) == email_lower).all()
        # Identify legacy users (those that are NOT the 'user' we just found)
        legacy_users = [u for u in legacy_matches if (not user or u.user_id != user.user_id)]

        if user and legacy_users:
            # MERGE CASE: Both target user (lamlb1) and legacy user (LamLB1) exist.
            # Move all data from legacy_users to user, then delete legacy_users.
            for legacy_user in legacy_users:
                # Update foreign keys
                db.query(Conversation).filter(Conversation.user_id == legacy_user.user_id).update({Conversation.user_id: user.user_id})
                db.query(Ticket).filter(Ticket.user_id == legacy_user.user_id).update({Ticket.user_id: user.user_id})
                db.query(Booking).filter(Booking.user_id == legacy_user.user_id).update({Booking.user_id: user.user_id})
                
                # Delete legacy user
                db.delete(legacy_user)
            
            db.commit()
            db.refresh(user)
            msg = "Account merged with legacy data"

        elif not user and legacy_users:
            # RENAME CASE: Only legacy user exists. Just rename it.
            user = legacy_users[0]
            user.email = email_lower
            db.commit()
            db.refresh(user)
            msg = "Welcome back"
            
        elif not user and not legacy_users:
            # CREATE CASE: No user exists.
            user = User(user_id=str(uuid.uuid4()), email=email_lower)
            db.add(user); db.commit(); db.refresh(user)
            msg = "Account created"
            
        return {"user_id": user.user_id, "email": user.email, "message": msg}
    except Exception as e:
        db.rollback()
        raise HTTPException(500, str(e))

@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        return ChatService.send_message(
            user_id=req.user_id, 
            conversation_id=req.conversation_id,
            message=req.message, 
            email=req.email.lower() if req.email else None
        )
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/history/list/{user_id}")
async def list_conversations(user_id: str):
    try:
        return {"conversations": ChatService.get_user_conversations(user_id)}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/history/{user_id}")
async def history(user_id: str, conversation_id: Optional[str] = None):
    try:
        return {"history": ChatService.get_history(user_id, conversation_id)}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/confirm/{conversation_id}")
async def confirm(conversation_id: str, req: ConfirmationRequest):
    try:
        return ChatService.confirm_action(conversation_id, req.confirmed)
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/reset/{user_id}")
async def reset(user_id: str, conversation_id: str):
    try:
        return ChatService.reset_conversation(user_id, conversation_id)
    except Exception as e:
        raise HTTPException(500, str(e))

@app.delete("/history/{user_id}/{conversation_id}")
async def delete_conversation(user_id: str, conversation_id: str):
    try:
        return ChatService.delete_conversation(user_id, conversation_id)
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/")
async def root():
    return FileResponse("static/login.html")

@app.get("/chat")
async def chat_page():
    return FileResponse("static/chat.html")

# Mount static files at root
# Note: Specific routes above take precedence over this mount
app.mount("/", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
