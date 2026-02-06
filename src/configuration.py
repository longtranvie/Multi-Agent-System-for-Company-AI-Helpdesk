"""
Configuration for Multi-Agent System
"""
import os
from dotenv import load_dotenv

# Load environment variables  
load_dotenv()

# Project Base Directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Data Configuration
DATA_FOLDER = os.path.join(BASE_DIR, "data")

# Qdrant Configuration
QDRANT_PATH = "qdrant_db"
COLLECTION_NAME = "policy_documents"
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# Model Configuration
EMBEDDING_MODEL = "text-embedding-3-small"
LLM_MODEL = "gpt-4o-mini"

# Tavily Configuration (for IT Agent)
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# LangSmith Configuration
LANGCHAIN_TRACING_V2 = "true"
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT") or "Multi_Agent_FPT_Support"

os.environ["LANGCHAIN_TRACING_V2"] = LANGCHAIN_TRACING_V2
os.environ["LANGCHAIN_PROJECT"] = LANGCHAIN_PROJECT
if os.getenv("LANGCHAIN_API_KEY"):
    os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGCHAIN_API_KEY")
