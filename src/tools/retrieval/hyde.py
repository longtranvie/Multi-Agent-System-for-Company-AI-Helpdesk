from typing import List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from src import configuration as config


class HypotheticalAnswer(BaseModel):
    """Hypothetical answer for HyDE"""
    answer: str = Field(description="Hypothetical detailed answer to the query")


class HyDETransformer:
    """
    HyDE (Hypothetical Document Embeddings) Transformer
    Generates a hypothetical answer to improve retrieval
    """
    
    def __init__(self, llm: ChatOpenAI):
        self.llm = llm
        self.structured_llm = llm.with_structured_output(HypotheticalAnswer)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert on FPT Software policies and regulations.
Generate a detailed, hypothetical answer to the user's question as if you had access to the policy documents.
Write in a formal, policy-document style.
This hypothetical answer will be used to find the actual documents."""),
            ("human", "{query}")
        ])
        
        self.chain = self.prompt | self.structured_llm
    
    def transform(self, query: str) -> str:
        """
        Transform query into hypothetical document
        
        Args:
            query: Original user query
            
        Returns:
            Hypothetical answer text (to be used for embedding search)
        """
        try:
            result = self.chain.invoke({"query": query})
            return result.answer
        except Exception as e:
            print(f"HyDE transformation failed: {e}, using original query")
            return query
