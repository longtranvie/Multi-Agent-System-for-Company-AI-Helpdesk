"""
Advanced RAG Tool for FAQ Agent
Includes: HyDE, Hybrid Search (BM25 + Vector), LLM Reranking, Failover to Tavily
"""
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from src import configuration as config
from src.tools.retrieval.loader import get_hybrid_retriever
from src.tools.retrieval.hyde import HyDETransformer
from src.tools.retrieval.reranker import LLMReranker
from src.utils.logger import log_tool_start, log_tool_end, log_retrieval_detail, logger

# Initialize Global Retriever Instance (Lazy load)
_retriever = None

def get_retriever_instance():
    global _retriever
    if _retriever is None:
        _retriever = get_hybrid_retriever()
    return _retriever

@tool
def search_fpt_policy(query: str) -> str:
    """
    Search for internal FPT company policy documents, guidelines, and rules.
    Use this tool when the user asks about internal procedures, benefits, or regulations.
    
    Args:
        query: The user's question about FPT policies
        
    Returns:
        Relevant policy information from internal documents
    """
    log_tool_start("search_fpt_policy", query)
    
    retriever = get_retriever_instance()
    llm = ChatOpenAI(model=config.LLM_MODEL, temperature=0)
    
    # 1. HyDE Transformation
    log_retrieval_detail("HyDE", f"Generating hypothetical answer for: '{query}'")
    hyde = HyDETransformer(llm) 
    search_query = hyde.transform(query)
    log_retrieval_detail("HyDE Conversion", f"Original: '{query}' -> Transformed: '{search_query[:100]}...'")
    
    docs = []
    try:
        # 2. Retrieval with Hybrid Search
        log_retrieval_detail("Hybrid Search", f"Querying Qdrant & BM25 with top_k=5 (RRF limit)")
        docs = retriever.invoke(search_query, top_k=5)
        
        if not docs:
            log_retrieval_detail("Hybrid Search", "❌ No documents found.")
        else:
            log_retrieval_detail("Hybrid Search", f"✅ Found {len(docs)} candidates.")
            
        # 3. LLM Reranking (Only if we have docs)
        final_docs = []
        if docs:
            log_retrieval_detail("Rerank", f"Reranking {len(docs)} documents...")
            reranker = LLMReranker(llm)
            reranked_docs = reranker.rerank(query, docs, top_k=5)
            
            # Filter low relevance scores (e.g. < 0.4)
            final_docs = [d for d in reranked_docs if d.metadata.get('rerank_score', 0) >= 0.4]
            log_retrieval_detail("Rerank", f"Selected {len(final_docs)} valid documents (score >= 0.4)")
            
        # === AUTOMATIC FAILOVER LOGIC REMOVED ===
        if not final_docs:
            log_retrieval_detail("Retrieval", "❌ No relevant internal docs found.")
            return "NO_RELEVANT_DOCS_FOUND: The internal policy documents do not contain information about this query."

        # Format Internal Results
        results = []
        for i, doc in enumerate(final_docs, 1):
            source = doc.metadata.get("pdf_name", doc.metadata.get("source", "Unknown Source"))
            page = doc.metadata.get("page", "?")
            score = doc.metadata.get("rerank_score", 0.0)
            content = doc.page_content
            results.append(f"Source {i} (Score: {score:.2f}): {source} (Page {page})\\nContent: {content}\\n")
        
        final_output = "\\n".join(results)
        log_tool_end("search_fpt_policy", final_output)
        return final_output
        
    except Exception as e:
        error_msg = f"Error searching documents: {str(e)}"
        logger.error(error_msg)
        return error_msg
