"""
Booking Management Tools

CRUD operations for meeting room bookings with HITL confirmation.
"""

from typing import Optional
from langchain_core.tools import tool
from datetime import datetime

from src.services.database import SessionLocal, Booking, BookingStatus, Room
from sqlalchemy import or_, and_, func
from src.utils.context import inject_email


@tool
def search_rooms(
    start_time: str,
    end_time: str,
    capacity: int = 1
) -> str:
    """
    Search for available meeting rooms.
    
    Args:
        start_time: Start time in (YYYY-MM-DD HH:MM)
        end_time: End time in (YYYY-MM-DD HH:MM)
        capacity: Minimum required capacity (default 1)
        
    Returns:
        List of available rooms with details.
    """
    db = SessionLocal()
    try:
        # Parse times
        start = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
        end = datetime.strptime(end_time, "%Y-%m-%d %H:%M")
        
        if start >= end:
            return "Invalid time range: Start time must be before end time."

        # 1. Filter by Capacity
        candidate_rooms = db.query(Room).filter(Room.capacity >= capacity, Room.is_active == True).all()
        
        if not candidate_rooms:
            return f"No rooms found with capacity >= {capacity}."

        available_rooms = []
        
        # Calculate day of week (0=Mon, 6=Sun) and time strings
        day_of_week = start.weekday()
        req_start_time = start.strftime("%H:%M")
        req_end_time = end.strftime("%H:%M")
        
        # Simple Business Rule: Rooms open 08:00 - 18:00, Mon-Fri (0-4)
        if day_of_week > 4:
            return "Rooms are closed on weekends (Saturday & Sunday)."
            
        if req_start_time < "08:00" or req_end_time > "18:00":
             return "Rooms are only open from 08:00 to 18:00."

        for room in candidate_rooms:
            # 2. Check for conflicting bookings
            # A conflict exists if: (StartA < EndB) and (EndA > StartB)
            conflict = db.query(Booking).filter(
                Booking.room_id == room.room_id,
                Booking.status == BookingStatus.SCHEDULED,
                Booking.start_time < end,
                Booking.end_time > start
            ).first()
            
            if not conflict:
                available_rooms.append(room)
        
        if not available_rooms:
            return "No rooms available for the selected time slot (Checked bookings)."
        
        result = "**Available Rooms**:\n\n"
        for r in available_rooms:
            result += f"🔹 **{r.room_name}** | Capacity: {r.capacity} | {r.location}\n   *Equipment*: {r.equipment}\n\n"
            
        return result
        
    except ValueError:
        return "Invalid time format. Please use YYYY-MM-DD HH:MM"
    except Exception as e:
        return f"Error searching rooms: {str(e)}"
    finally:
        db.close()


@tool
def book_room(
    room_name: str,
    reason: str,
    start_time: str,
    end_time: str,
    customer_name: Optional[str] = None,
    customer_phone: Optional[str] = None,
    note: Optional[str] = None,
    email: Optional[str] = None,
    state: Optional[dict] = None
) -> str:
    """
    Book a specific meeting room.
    
    Args:
        room_name: Name of the room to book (required)
        reason: Purpose of the meeting (required)
        start_time: Start YYYY-MM-DD HH:MM (required)
        end_time: End YYYY-MM-DD HH:MM (required)
        state: Agent state for context injection
        
    Returns:
        Success message with booking_id or conflict error.
    """
    db = SessionLocal()
    try:
        # Parse times
        try:
            start = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            end = datetime.strptime(end_time, "%Y-%m-%d %H:%M")
        except ValueError:
            return "Invalid time format. Please use YYYY-MM-DD HH:MM"
            
        if start >= end:
            return "Invalid time range: Start time must be before end time."

        # Find room
        room = db.query(Room).filter(Room.room_name == room_name).first()
        if not room:
            return f"Room '{room_name}' not found."

        # --- VALIDATION 1: Check Operating Hours (Simple Rule) ---
        day_of_week = start.weekday()
        req_start_time = start.strftime("%H:%M")
        req_end_time = end.strftime("%H:%M")
        
        if day_of_week > 4:
            return f"Rooms are closed on weekends."
        
        if req_start_time < "08:00" or req_end_time > "18:00":
             return f"Rooms are only open from 08:00 to 18:00."

        # --- VALIDATION 2: Check Existing Bookings ---
        conflict = db.query(Booking).filter(
            Booking.room_id == room.room_id,
            Booking.status == BookingStatus.SCHEDULED,
            Booking.start_time < end,
            Booking.end_time > start
        ).first()
        
        if conflict:
            return f"Room '{room_name}' is already booked during this time."

        # Auto-inject email
        tool_input = {
            "email": email,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "note": note
        }
        if state:
            tool_input = inject_email(tool_input, state)
        
        # Create booking
        booking = Booking(
            reason=reason,
            room_id=room.room_id,
            start_time=start,
            end_time=end,
            customer_name=tool_input.get("customer_name"),
            customer_phone=tool_input.get("customer_phone"),
            note=tool_input.get("note"),
            email=tool_input.get("email"),
            user_id=state.get("user_id") if state else None,
            status=BookingStatus.SCHEDULED
        )
        
        db.add(booking)
        db.commit()
        db.refresh(booking)
        
        return f"**Request Confirmed!**\n\nBooking ID: `{booking.booking_id}`\nRoom: **{room.room_name}**\nTime: {start_time} - {end_time}\nReason: {reason}"
        
    except Exception as e:
        db.rollback()
        return f"Error creating booking: {str(e)}"
    finally:
        db.close()


@tool
def track_booking(booking_id: str) -> str:
    """
    Track the status of an existing booking.
    
    Args:
        booking_id: The ID of the booking to track
        
    Returns:
        Booking details including status and information
    """
    db = SessionLocal()
    try:
        booking = db.query(Booking).filter_by(booking_id=booking_id).first()
        
        if not booking:
            return f"Booking not found with ID: {booking_id}"
            
        room_name = booking.room.room_name if booking.room else "Unknown Room"
        
        return f"""Booking Details:

Booking ID: {booking.booking_id}
Status: {booking.status.value}
Room: {room_name}
Reason: {booking.reason}
Time: {booking.start_time.strftime('%Y-%m-%d %H:%M')} - {booking.end_time.strftime('%H:%M')}
Customer Name: {booking.customer_name or 'N/A'}
Customer Phone: {booking.customer_phone or 'N/A'}
Email: {booking.email or 'N/A'}
Note: {booking.note or 'N/A'}
Created: {booking.created_at.strftime('%Y-%m-%d %H:%M')}
"""
        
    except Exception as e:
        return f"Error tracking booking: {str(e)}"
    finally:
        db.close()


@tool
def update_booking(
    booking_id: str,
    reason: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    customer_name: Optional[str] = None,
    customer_phone: Optional[str] = None,
    note: Optional[str] = None,
    email: Optional[str] = None,
    state: Optional[dict] = None
) -> str:
    """
    Update an existing booking.
    
    Args:
        booking_id: The ID of the booking to update (required)
        reason: New reason/purpose (optional)
        start_time: New start time in format YYYY-MM-DD HH:MM (optional)
        end_time: New end time in format YYYY-MM-DD HH:MM (optional)
        customer_name: Updated name (optional)
        customer_phone: Updated phone (optional)
        note: Updated notes (optional)
        email: Updated email (optional, auto-injected from context)
        state: Agent state for context injection
        
    Returns:
        Success or error message
    """
    db = SessionLocal()
    try:
        booking = db.query(Booking).filter_by(booking_id=booking_id).first()
        
        if not booking:
            return f"Booking not found with ID: {booking_id}"
        
        # Auto-inject email for logging
        tool_input = {
            "email": email,
            "customer_name": customer_name,
            "customer_phone": customer_phone
        }
        if state and email is not None:
            tool_input = inject_email(tool_input, state)
        
        # Update fields
        if reason:
            booking.reason = reason
        
        # Handle time updates (blind update for now, ideally should check conflicts)
        if start_time:
            try:
                booking.start_time = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            except ValueError:
                return f"Invalid start_time format."
        if end_time:
            try:
                booking.end_time = datetime.strptime(end_time, "%Y-%m-%d %H:%M")
            except ValueError:
                return f"Invalid end_time format."
        
        if tool_input.get("customer_name"):
            booking.customer_name = tool_input["customer_name"]
        if tool_input.get("customer_phone"):
            booking.customer_phone = tool_input["customer_phone"]
        if note:
            booking.note = note
        if tool_input.get("email"):
            booking.email = tool_input["email"]
        
        booking.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(booking)
        
        return f"Booking {booking_id} updated successfully!\n\nStatus: {booking.status.value}\nUpdated: {booking.updated_at.strftime('%Y-%m-%d %H:%M')}"
        
    except Exception as e:
        db.rollback()
        return f"Error updating booking: {str(e)}"
    finally:
        db.close()


@tool
def cancel_booking(booking_id: str) -> str:
    """
    Cancel an existing booking.
    
    Args:
        booking_id: The ID of the booking to cancel
        
    Returns:
        Success or error message
        
    Note: This tool requires HITL confirmation before execution.
    Cannot cancel bookings with status "Finished".
    """
    db = SessionLocal()
    try:
        booking = db.query(Booking).filter_by(booking_id=booking_id).first()
        
        if not booking:
            return f"Booking not found with ID: {booking_id}"
        
        # Validation: Cannot cancel finished bookings
        if booking.status == BookingStatus.FINISHED:
            return f"Cannot cancel booking with status 'Finished'. The meeting has already concluded."
        
        if booking.status == BookingStatus.CANCELED:
            return f"Booking {booking_id} is already canceled."
        
        booking.status = BookingStatus.CANCELED
        booking.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(booking)
        
        return f"✅ Booking {booking_id} canceled successfully!\n\nStatus: {booking.status.value}\nCanceled: {booking.updated_at.strftime('%Y-%m-%d %H:%M')}"
        
    except Exception as e:
        db.rollback()
        return f"❌ Error canceling booking: {str(e)}"
    finally:
        db.close()


@tool
def query_bookings(
    email: Optional[str] = None,
    limit: int = 5,
    state: Optional[dict] = None
) -> str:
    """
    List room bookings created by a specific user (by email).
    
    Args:
        email: Email address to filter by (optional, auto-injected)
        limit: Number of bookings to return (default 5)
        state: Agent state for context injection
        
    Returns:
        List of bookings with brief details
    """
    db = SessionLocal()
    try:
        # 1. Try to filter by user_id (State-based, best for merged accounts)
        user_id = state.get("user_id") if state else None
        
        # 2. Prepare email for fallback or display
        target_email = email
        if state and not target_email:
            target_email = state.get("email")

        # Build Query
        query = db.query(Booking)
        
        if user_id:
             query = query.filter(Booking.user_id == user_id)
        elif target_email:
             query = query.filter(func.lower(Booking.email) == target_email.lower())
        else:
            return "❌ Error: Could not identify user. Please provide email."

        bookings = query.order_by(Booking.start_time.desc()).limit(limit).all()
        
        if not bookings:
            return f"ℹ️ No bookings found for account."
            
        result = f"📅 **Bookings for {target_email}:**\n\n"
        for b in bookings:
            room_name = b.room.room_name if b.room else "Unknown Room"
            time_str = b.start_time.strftime('%Y-%m-%d %H:%M')
            result += f"🔹 **#{b.booking_id[:8]}...** | {b.status.value}\n   *Room*: {room_name}\n   *Time*: {time_str}\n\n"
            
        return result
        
    except Exception as e:
        return f"❌ Error querying bookings: {str(e)}"
    finally:
        db.close()
