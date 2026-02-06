# Multi-Agent Hierarchical Customer Support System

A production-grade **Multi-Agent AI System** for FPT Customer Support, featuring hierarchical agent routing, Human-in-the-Loop (HITL) confirmations, and persistent chat history.

## 🏗️ Architecture

### Multi-Agent System (2-Layer Routing)
The system uses a sophisticated 2-layer routing mechanism to ensure efficient and accurate handling of user requests:

1.  **Layer 1: Semantic Routing**
    *   **Semantic Router**: Analyzes the intent of the incoming message.
    *   *Routes to*:
        *   **General Chat**: For greetings and casual conversation.
        *   **Refusal**: For out-of-scope or unsafe queries.
        *   **Supervisor**: For task-oriented requests.

2.  **Layer 2: Functional Supervisor Routing**
    *   **Supervisor Agent**: Receives task-based requests and delegates them to the appropriate specialist agent.
    *   *Routes to*:
        *   **FAQ Agent**: Answers questions about FPT policies using RAG.
        *   **Ticket Agent**: Manages IT support tickets (create, track, update, query).
        *   **IT Agent**: Provides IT troubleshooting using web search.
        *   **Booking Agent**: Handles meeting room bookings (search, book, track, update, cancel).

### Technology Stack
- **Backend**: FastAPI + LangGraph + SQLAlchemy
- **Frontend**: HTML + CSS + JavaScript (Vanilla)
- **Database**: SQLite (development)
- **AI**: OpenAI GPT-4, LangChain, Qdrant (vector DB)
- **Persistence**: LangGraph SQLite Checkpointer

## 📁 Project Structure

```
Multi_Agent/
├── api.py                          # FastAPI server with all endpoints
├── main.py                         # CLI tester (no server required)
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables
│
├── src/
│   ├── agents/                     # Agent definitions and Graph logic
│   │   ├── nodes/                  # Individual agent implementations
│   │   │   ├── booking_agent.py
│   │   │   ├── faq_agent.py
│   │   │   ├── ticket_agent.py
│   │   │   ├── it_agent.py
│   │   │   ├── supervisor.py
│   │   │   ├── semantic_router.py
│   │   │   └── ...
│   │   ├── prompts.py              # Centralized agent prompts
│   │   ├── state.py                # Agent state schema
│   │   └── workflow.py             # Graph construction & orchestration
│   │
│   ├── services/
│   │   ├── database.py             # SQLAlchemy models & DB connection
│   │   └── chat_service.py         # Business logic contract
│   │
│   ├── tools/                      # Tool definitions
│   │   ├── rag_tool.py             # FAQ search (Qdrant RAG)
│   │   ├── search_tool.py          # Tavily web search
│   │   ├── ticket_tools.py         # Ticket CRUD operations
│   │   └── booking_tools.py        # Booking CRUD operations
│   │
│   └── utils/
│       └── context.py              # Email auto-injection utilities
│
├── static/                         # Frontend files
│   ├── login.html                  # Login page (@fpt.com enforcement)
│   ├── chat.html                   # Main chat interface
│   ├── style.css                   # Premium ChatGPT-inspired CSS
│   └── script.js                   # Frontend logic
│
└── data/                           # Auto-created
    ├── multi_agent.db              # Main database
    └── checkpoints.db              # LangGraph persistence
```

## 🗄️ Database Schema

### 1. User Table
- `user_id` (PK, UUID)
- `email` (Unique, @fpt.com only)
- `created_at`

### 2. Conversation Table
- `conversation_id` (PK, UUID)
- `user_id` (FK → User)
- `email` (nullable, from context)
- `created_at`, `updated_at`

### 3. Message Table
- `message_id` (PK, UUID)
- `conversation_id` (FK → Conversation)
- `role` (user/assistant/system)
- `content` (TEXT)
- `timestamp`

### 4. Ticket Table
- `ticket_id` (PK, UUID)
- `user_id` (FK → User, nullable)
- `content`, `description` (required)
- `customer_name`, `customer_phone` (optional)
- `email` (optional, auto-injected)
- `status` (Pending, Resolving, Canceled, Finished)
- `created_at`, `updated_at`

### 5. Room Table
- `room_id` (PK, UUID)
- `room_name` (Unique)
- `capacity` (Integer)
- `location` (String)
- `equipment` (String)
- `is_active` (Boolean)

### 6. Booking Table
- `booking_id` (PK, UUID)
- `user_id` (FK → User, nullable)
- `room_id` (FK → Room)
- `reason` (required)
- `start_time`, `end_time` (DateTime)
- `customer_name`, `customer_phone`, `note` (optional)
- `email` (optional, auto-injected)
- `status` (Scheduled, Canceled, Finished)
- `created_at`, `updated_at`

## 🚀 Getting Started

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup Environment Variables
Ensure `.env` contains:
```env
OPENAI_API_KEY=your_key
QDRANT_URL=your_qdrant_url
QDRANT_API_KEY=your_qdrant_key
TAVILY_API_KEY=your_tavily_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
```

### 3. Initialize Database
```bash
python -c "from src.services.database import init_db; init_db()"
```
*Note: This will also seed initial room data.*

### 4. Run the Application

#### Option A: FastAPI Server (Recommended)
```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```
Then open: http://localhost:8000/login.html

#### Option B: CLI Tester (Development)
```bash
python main.py
```

## 🔄 API Endpoints

### Authentication
- `POST /auth/login` - Login with @fpt.com email

### Chat
- `POST /chat` - Send message and get response
- `GET /history/{user_id}` - Retrieve chat history
- `POST /reset/{user_id}` - Reset conversation

### HITL Confirmation
- `POST /confirm/{conversation_id}` - Confirm or cancel pending actions

## 🎯 Features

### ✅ Implemented
- **Advanced Routing**: Semantic intent detection + Functional specialist routing.
- **Context Injection**: Automatically injects user email and ID into tool calls.
- **Robust Persistence**: SQLite-based chat history and LangGraph state checkpoints.
- **Room Management**: Search for rooms by time and capacity, handling conflicts.
- **Ticket Management**: Full CRUD lifecycle for IT support tickets.
- **User Management**: strict @fpt.com email enforcement and user merging logic.
- **Frontend**: Premium, responsive, glassmorphism design with markdown support.

### 📝 Usage Examples

**Room Search & Booking:**
```
User: Find a room for 5 people tomorrow at 2 PM.
→ Booking Agent: Checks availability, returns list of rooms.
User: Book the Conference Room A.
→ Booking Agent: Asks for details → HITL Confirmation → Creates Booking.
```

**Ticket Querying:**
```
User: Show me my open tickets.
→ Ticket Agent: Queries DB for tickets linked to user_id/email → Displays list.
```

**IT Support:**
```
User: My VPN isn't connecting.
→ IT Agent: Uses Tavily search to find troubleshooting steps for FPT VPN.
```

## 🔧 Troubleshooting

### Database Issues
If you encounter schema errors or need to reset:
```bash
# Delete the data directory (WARNING: deeply persistent data loss)
rm -rf data/
# Re-initialize
python -c "from src.services.database import init_db; init_db()"
```

### Frontend Not Loading
Ensure you are accessing the correct path: `http://localhost:8000/login.html`.
