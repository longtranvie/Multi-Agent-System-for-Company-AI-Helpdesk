from typing import List, Optional
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from src import configuration as config


class LLMRerankScore(BaseModel):
    """
    Score for document relevance (0.0 to 1.0)
    """
    score: float = Field(description="Relevance score from 0.0 to 1.0")
    reasoning: str = Field(description="Brief explanation of the score")


class LLMReranker:
    """
    LLM-based Reranker with Explicit Scoring Rubric
    Uses detailed criteria for stable, reproducible relevance scoring
    """
    
    def __init__(self, llm: Optional[ChatOpenAI] = None):
        """
        Args:
            llm: Language model for scoring
        """
        self.llm = llm or ChatOpenAI(model=config.LLM_MODEL, temperature=0)
        self.structured_llm = self.llm.with_structured_output(LLMRerankScore)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a document relevance scoring expert. Score how relevant a document is to a query from 0.0 to 1.0.

SCORING GUIDELINES:

HIGH RELEVANCE (0.7 - 1.0):
Document directly answers the query OR contains the specific information requested
Contains key terms from the query (exact match or clear synonyms)
Context matches the query domain (e.g., both about HR policies)
→ Score 0.9-1.0: Perfect match with specific details
→ Score 0.7-0.9: Good match, relevant information

MEDIUM RELEVANCE (0.4 - 0.7):
Document discusses related topics but doesn't directly answer
Contains some relevant keywords or concepts
Context is in the same general domain
→ Score 0.5-0.7: Moderately relevant, useful context
→ Score 0.4-0.5: Somewhat related, limited usefulness

LOW RELEVANCE (0.0 - 0.4):
Document is about a different topic
Missing most key terms from query
Context is from a different domain
→ Score 0.2-0.4: Tangentially related
→ Score 0.0-0.2: Not relevant

💡 IMPORTANT RULES:
1. Be LENIENT - if document has ANY useful information, score ≥ 0.4
2. Only give 0.0-0.3 if document is truly unrelated
3. Most documents from retrieval should score 0.4+
4. Focus on: Does this help answer the query?

EXAMPLES:

Query: "What is the minimum wage?"
Doc: "The minimum wage is $15/hour as of 2024"
→ Score: 1.0 (perfect answer)

Query: "What is the minimum wage?"
Doc: "Employee compensation includes base salary, bonuses, and benefits"
→ Score: 0.6 (related to compensation, somewhat useful)

Query: "What is the minimum wage?"
Doc: "Our training program ensures quality onboarding"
→ Score: 0.2 (different topic, not useful)"""),
            ("human", """Query: {query}

Document: {document}

Score this document's relevance. Provide a brief reasoning.""")
        ])
        
        self.chain = self.prompt | self.structured_llm

    
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: int = 5
    ) -> List[Document]:
        """
        Rerank documents using LLM scoring
        
        Args:
            query: Search query
            documents: Documents to rerank
            top_k: Number of top documents to return
            
        Returns:
            Top-k reranked documents
        """
        if not documents:
            return []
        
        
        # Score each document
        scored_docs = []
        for i, doc in enumerate(documents):
            try:
                # Truncate long documents for scoring
                doc_preview = doc.page_content[:500]
                result = self.chain.invoke({
                    "query": query,
                    "document": doc_preview
                })
                scored_docs.append((doc, result.score))
            except Exception as e:
                # Fallback: keep original order
                scored_docs.append((doc, 0.5))
        
        # Sort by score
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        
        # Add metadata
        reranked = []
        for i, (doc, score) in enumerate(scored_docs[:top_k]):
            doc.metadata['rerank_score'] = float(score)
            doc.metadata['rerank_position'] = i + 1
            reranked.append(doc)
        
        return reranked
