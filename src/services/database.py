"""
Database Layer for Multi-Agent System

This module contains all SQLAlchemy ORM models and database setup.
Tables: User, Conversation, Message, Ticket, Booking
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Enum,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Base class for all models
Base = declarative_base()


# Enums
class TicketStatus(str, PyEnum):
    PENDING = "Pending"
    RESOLVING = "Resolving"
    CANCELED = "Canceled"
    FINISHED = "Finished"


class BookingStatus(str, PyEnum):
    SCHEDULED = "Scheduled"
    CANCELED = "Canceled"
    FINISHED = "Finished"


class MessageRole(str, PyEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


# Models
class User(Base):
    """User table for authentication"""
    __tablename__ = "users"

    user_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)  # @fpt.com only
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="user")
    bookings = relationship("Booking", back_populates="user")


class Conversation(Base):
    """Conversation table for chat history storage"""
    __tablename__ = "conversations"

    conversation_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False, index=True)
    email = Column(String, nullable=True)  # nullable, from context
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    """Message table for chat message storage"""
    __tablename__ = "messages"

    message_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String, ForeignKey("conversations.conversation_id"), nullable=False, index=True)
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")


class Ticket(Base):
    """Ticket table for support tickets"""
    __tablename__ = "tickets"

    ticket_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.user_id"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    customer_name = Column(String, nullable=True)
    customer_phone = Column(String, nullable=True)
    email = Column(String, nullable=True)  # auto-injected from context
    status = Column(Enum(TicketStatus), default=TicketStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="tickets")


class Room(Base):
    """Room table for meeting room details"""
    __tablename__ = "rooms"

    room_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    room_name = Column(String, unique=True, nullable=False)
    capacity = Column(Integer, nullable=False)
    location = Column(String, nullable=False) # e.g., "Floor 1, F-Town 3"
    equipment = Column(Text, nullable=True) # e.g., "Projector, Whiteboard, Video Conference"
    is_active = Column(Boolean, default=True)
    
    # Relationships
    bookings = relationship("Booking", back_populates="room")


class Booking(Base):
    """Booking table for room bookings"""
    __tablename__ = "bookings"

    booking_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.user_id"), nullable=True, index=True)
    room_id = Column(String, ForeignKey("rooms.room_id"), nullable=True) # Linked room
    customer_name = Column(String, nullable=True)
    customer_phone = Column(String, nullable=True)
    email = Column(String, nullable=True)  # auto-injected from context
    reason = Column(Text, nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    note = Column(Text, nullable=True)
    status = Column(Enum(BookingStatus), default=BookingStatus.SCHEDULED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="bookings")
    room = relationship("Room", back_populates="bookings")


# Database setup
DATABASE_URL = "sqlite:///./data/multi_agent.db"
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db():
    """Initialize database - create all tables and seed data"""
    import os
    
    # Create data directory if it doesn't exist
    os.makedirs("data", exist_ok=True)
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Seed initial rooms and schedules if empty
    db = SessionLocal()
    try:
        # 1. Seed Rooms if missing
        if db.query(Room).count() == 0:
            rooms = [
                Room(room_name="F-Town 1", capacity=10, location="Floor 1, F-Town 3", equipment="Projector, Whiteboard"),
                Room(room_name="F-Town 2", capacity=20, location="Floor 2, F-Town 3", equipment="TV, Video Conference"),
                Room(room_name="F-Ville Grand", capacity=50, location="Floor 1, F-Ville", equipment="Projector, Stage, Sound System"),
                Room(room_name="Small Meeting 1", capacity=4, location="Floor 3, F-Town 3", equipment="Whiteboard Only"),
            ]
            db.add_all(rooms)
            db.commit()
            print("✅ Seeded initial rooms")
            
    except Exception as e:
        print(f"⚠️ Error seeding database: {e}")
    finally:
        db.close()
        
    print("✅ Database initialized successfully at data/multi_agent.db")



def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
