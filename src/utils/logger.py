import logging
import os
import sys
from datetime import datetime

# Setup Logging Directory
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "multi_agent_trace.log")

# Configure Logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("Multi_Agent")

def log_agent_step(step_name: str, details: str):
    """Log high-level agent steps (Node transitions)"""
    logger.info(f"🤖 [AGENT STEP] {step_name}: {details}")

def log_tool_start(tool_name: str, input_data: str):
    """Log tool execution start"""
    logger.info(f"🛠️  [TOOL START] {tool_name} | Input: {input_data}")

def log_tool_end(tool_name: str, output_data: str):
    """Log tool execution end (truncated if too long)"""
    clean_output = str(output_data)[:500] + "..." if len(str(output_data)) > 500 else str(output_data)
    logger.info(f"✅ [TOOL END] {tool_name} | Output: {clean_output}")

def log_retrieval_detail(phase: str, info: str):
    """Log specific RAG internal details (HyDE, RRF, Rerank)"""
    logger.info(f"🔍 [RETRIEVAL] {phase}: {info}")
