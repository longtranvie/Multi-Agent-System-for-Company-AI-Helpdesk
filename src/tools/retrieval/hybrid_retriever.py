"""
Hybrid Search Module
- BM25: Keyword-based search 
- Vector Search: Semantic search
- RRF: Reciprocal Rank Fusion for combining results
"""
from typing import List, Dict, Tuple
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever
from langchain_core.retrievers import BaseRetriever
import numpy as np


class RRFRetriever:
    """
    Reciprocal Rank Fusion (RRF) Retriever
    Combines results from multiple retrievers using rank-based fusion
    """
    
    def __init__(
        self,
        retrievers: List[BaseRetriever],
        weights: List[float] = None,
        k: int = 60
    ):
        """
        Args:
            retrievers: List of retrievers to combine
            weights: Optional weights for each retriever (default: equal weights)
            k: RRF constant for smoothing (default: 60)
        """
        self.retrievers = retrievers
        self.weights = weights or [1.0] * len(retrievers)
        self.k = k
        
        if len(self.weights) != len(self.retrievers):
            raise ValueError("Number of weights must match number of retrievers")
    
    def invoke(self, query: str, top_k: int = 5) -> List[Document]:
        """
        Retrieve documents using RRF
        
        Args:
            query: Search query
            top_k: Number of documents to return
            
        Returns:
            List of top-k documents ranked by RRF score
        """
        # Get results from all retrievers
        all_results = []
        for retriever in self.retrievers:
            try:
                results = retriever.invoke(query)
                all_results.append(results)
            except Exception as e:
                print(f"Warning: Retriever failed: {e}")
                all_results.append([])
        
        # Calculate RRF scores (returns dict of idx -> (doc, score))
        idx_to_doc_score = self._calculate_rrf_scores(all_results)
        
        # Sort by score and return top-k
        sorted_items = sorted(
            idx_to_doc_score.items(),
            key=lambda x: x[1][1],  # x[1][1] is the score
            reverse=True
        )[:top_k]
        
        return [doc for idx, (doc, score) in sorted_items]
    
    def _calculate_rrf_scores(
        self,
        results_list: List[List[Document]]
    ) -> Dict[int, float]:
        """
        Calculate RRF scores for documents
        
        Formula: RRF(d) = Σ weight_i / (k + rank_i(d))
        
        Returns:
            Dict mapping document index to RRF score
        """
        # Build a mapping of doc_key -> (doc_index, doc_object)
        doc_registry = {}  # doc_key -> (global_idx, doc)
        global_idx = 0
        
        for results in results_list:
            for doc in results:
                doc_key = self._get_doc_key(doc)
                if doc_key not in doc_registry:
                    doc_registry[doc_key] = (global_idx, doc)
                    global_idx += 1
        
        # Calculate RRF scores using doc_key
        doc_key_scores = {}
        
        for retriever_idx, results in enumerate(results_list):
            weight = self.weights[retriever_idx]
            
            for rank, doc in enumerate(results, start=1):
                doc_key = self._get_doc_key(doc)
                
                # Calculate RRF contribution
                rrf_score = weight / (self.k + rank)
                
                # Accumulate scores
                if doc_key in doc_key_scores:
                    doc_key_scores[doc_key] += rrf_score
                else:
                    doc_key_scores[doc_key] = rrf_score
        
        # Convert back to index-based mapping
        idx_scores = {}
        for doc_key, score in doc_key_scores.items():
            idx, _ = doc_registry[doc_key]
            idx_scores[idx] = score
        
        # Build final result: index -> (doc, score)
        result = {}
        for doc_key, (idx, doc) in doc_registry.items():
            if idx in idx_scores:
                result[idx] = (doc, idx_scores[idx])
        
        return result
    
    def _get_doc_key(self, doc: Document) -> str:
        """Generate unique key for document"""
        # Use content hash or metadata
        return f"{doc.page_content[:100]}_{doc.metadata.get('source', '')}"


class HybridSearchRetriever:
    """
    Hybrid Search combining BM25 and Vector Search
    """
    
    def __init__(
        self,
        vector_retriever: BaseRetriever,
        documents: List[Document],
        bm25_weight: float = 0.5,
        vector_weight: float = 0.5,
        k: int = 60
    ):
        self.vector_retriever = vector_retriever
        
        # Initialize BM25 retriever
        self.bm25_retriever = BM25Retriever.from_documents(documents)
        
        # Create RRF retriever
        self.rrf_retriever = RRFRetriever(
            retrievers=[self.bm25_retriever, self.vector_retriever],
            weights=[bm25_weight, vector_weight],
            k=k
        )
    
    def invoke(self, query: str, top_k: int = 5) -> List[Document]:
        return self.rrf_retriever.invoke(query, top_k=top_k)
