from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from src import configuration as config
from src.tools.retrieval.hybrid_retriever import HybridSearchRetriever

def get_hybrid_retriever():
    """
    Initialize and return the Hybrid Search Retriever.
    Uses Qdrant for Vector Search and in-memory BM25.
    """
    embeddings = OpenAIEmbeddings(model=config.EMBEDDING_MODEL)
    
    # 1. Load Vector Store
    if config.QDRANT_URL:
        vector_store = QdrantVectorStore.from_existing_collection(
            embedding=embeddings,
            collection_name=config.COLLECTION_NAME,
            url=config.QDRANT_URL,
            api_key=config.QDRANT_API_KEY,
        )
    else:
        vector_store = QdrantVectorStore.from_existing_collection(
            embedding=embeddings,
            collection_name=config.COLLECTION_NAME,
            path=config.QDRANT_PATH,
        )
    
    # 2. Create Vector Retriever
    vector_retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 10}
    )
    
    # 3. Initialize BM25 (Hack: Load docs from Vector Store)
    # Ideally, you should maintain a separate doc store or cache.
    # Here we fetch a subset of docs to initialize BM25 (or all if possible).
    # NOTE: Fetching ALL docs might be slow for large DBs. 
    # For this "Advanced RAG" scope, we assume a manageable dataset or fetch top-k large enough.
    print("Loading documents for BM25 initialization...")
    try:
        # Limit to 200 recent docs for BM25 context in this demo
        all_docs = vector_store.similarity_search("", k=200) 
        print(f"Loaded {len(all_docs)} documents for BM25.")
    except Exception as e:
        print(f"Warning: Could not load docs for BM25: {e}")
        all_docs = []
        
    if not all_docs:
        print("Warning: No documents found for BM25. Hybrid search will rely on Vector only.")
        
    # 4. Create Hybrid Retriever
    hybrid_retriever = HybridSearchRetriever(
        vector_retriever=vector_retriever,
        documents=all_docs
    )
    
    return hybrid_retriever
