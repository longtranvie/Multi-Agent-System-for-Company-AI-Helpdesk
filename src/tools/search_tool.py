"""
Web Search Tool using Tavily
For IT Agent and failover from FAQ Agent
"""
from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from src import configuration as config
from src.utils.logger import log_tool_start, log_tool_end
import os

# Ensure API Key is set
if config.TAVILY_API_KEY:
    os.environ["TAVILY_API_KEY"] = config.TAVILY_API_KEY

@tool
def tavily_search(query: str) -> str:
    """
    Search the internet for current events, news, IT troubleshooting guides, or general information.
    Use this when internal policy documents don't have the answer or for technical IT questions.
    
    Args:
        query: The search query
        
    Returns:
        Web search results with relevant information
    """
    log_tool_start("tavily_search", query)
    
    try:
        search_tool = TavilySearchResults(max_results=3)
        results = search_tool.invoke(query)
        
        # Format results
        formatted = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            url = result.get("url", "")
            content = result.get("content", "No content available")
            formatted.append(f"{i}. {title}\\nURL: {url}\\n{content}\\n")
        
        output = "\\n".join(formatted)
        log_tool_end("tavily_search", output)
        return output
        
    except Exception as e:
        error_msg = f"Error in web search: {str(e)}"
        log_tool_end("tavily_search", error_msg)
        return error_msg
