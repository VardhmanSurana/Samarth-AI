"""
Hybrid RAG Tool: Vector Search (0.6) + BM25 (0.4)
Used by Agent 1 for API selection.
"""
import json
import chromadb
from pathlib import Path
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

class HybridRAG:
    """
    Hybrid Retrieval-Augmented Generation using:
    - Vector Search (semantic similarity) - 60% weight
    - BM25 (keyword matching) - 40% weight
    """
    
    def __init__(
        self,
        chroma_path: str = "chroma_db",
        metadata_dir: str = "data/metadata",
        model_name: str = "all-MiniLM-L6-v2",
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4
    ):
        self.chroma_path = Path(chroma_path)
        self.metadata_dir = Path(metadata_dir)
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        
        # Load embedding model
        print(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        
        # Load ChromaDB
        print(f"Loading ChromaDB from: {chroma_path}")
        self.client = chromadb.PersistentClient(path=str(self.chroma_path))
        self.collection = self.client.get_collection("datasets")
        
        # Build BM25 index
        print("Building BM25 index...")
        self._build_bm25_index()
        
        print(f"HybridRAG initialized with {self.collection.count()} datasets")
    
    def _build_bm25_index(self):
        """Build BM25 index from all dataset metadata."""
        # Get all documents from ChromaDB
        all_docs = self.collection.get(include=["documents", "metadatas"])
        
        self.bm25_docs = all_docs["documents"]
        self.bm25_ids = all_docs["ids"]
        self.bm25_metadatas = all_docs["metadatas"]
        
        # Tokenize documents for BM25
        tokenized_docs = [doc.lower().split() for doc in self.bm25_docs]
        self.bm25 = BM25Okapi(tokenized_docs)
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        include_metadata: bool = True
    ) -> List[Dict]:
        """
        Hybrid search combining vector and BM25 scores.
        
        Args:
            query: User query string
            top_k: Number of results to return
            include_metadata: Whether to load full metadata from JSON files
            
        Returns:
            List of dicts with resource_id, title, score, and optionally full metadata
        """
        # 1. Vector Search
        query_embedding = self.model.encode([query]).tolist()
        vector_results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k * 2,  # Get more candidates for reranking
            include=["metadatas", "distances"]
        )
        
        # 2. BM25 Search
        tokenized_query = query.lower().split()
        bm25_scores = self.bm25.get_scores(tokenized_query)
        
        # Get top BM25 results
        bm25_top_indices = sorted(
            range(len(bm25_scores)),
            key=lambda i: bm25_scores[i],
            reverse=True
        )[:top_k * 2]
        
        # 3. Combine scores
        combined_scores = {}
        
        # Add vector scores (convert distance to similarity: 1 - distance)
        for meta, dist in zip(vector_results["metadatas"][0], vector_results["distances"][0]):
            resource_id = meta["resource_id"]
            vector_score = 1 - dist  # Convert distance to similarity
            combined_scores[resource_id] = {
                "vector": vector_score,
                "bm25": 0,
                "metadata": meta
            }
        
        # Add BM25 scores (normalize to 0-1 range)
        max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
        for idx in bm25_top_indices:
            resource_id = self.bm25_ids[idx]
            bm25_score = bm25_scores[idx] / max_bm25
            
            if resource_id in combined_scores:
                combined_scores[resource_id]["bm25"] = bm25_score
            else:
                combined_scores[resource_id] = {
                    "vector": 0,
                    "bm25": bm25_score,
                    "metadata": self.bm25_metadatas[idx]
                }
        
        # 4. Calculate final scores
        for resource_id in combined_scores:
            vector_score = combined_scores[resource_id]["vector"]
            bm25_score = combined_scores[resource_id]["bm25"]
            combined_scores[resource_id]["final"] = (
                self.vector_weight * vector_score +
                self.bm25_weight * bm25_score
            )
        
        # 5. Sort by final score and get top_k
        sorted_results = sorted(
            combined_scores.items(),
            key=lambda x: x[1]["final"],
            reverse=True
        )[:top_k]
        
        # 6. Format results
        results = []
        for resource_id, scores in sorted_results:
            result = {
                "resource_id": resource_id,
                "title": scores["metadata"]["title"],
                "api_filters": json.loads(scores["metadata"]["api_filters"]),
                "score": scores["final"],
                "vector_score": scores["vector"],
                "bm25_score": scores["bm25"],
            }
            
            # Load full metadata if requested
            if include_metadata:
                metadata_path = self.metadata_dir / f"{resource_id}.json"
                if metadata_path.exists():
                    with open(metadata_path, "r", encoding="utf-8") as f:
                        full_metadata = json.load(f)
                    result["metadata"] = full_metadata
            
            results.append(result)
        
        return results
    
    def search_with_filters(
        self,
        query: str,
        required_filters: List[str] = None,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search with filter requirements.
        
        Args:
            query: User query string
            required_filters: List of required filter names (e.g., ["state", "crop"])
            top_k: Number of results to return
            
        Returns:
            List of results that have all required filters
        """
        # Get more candidates (increased from 3x to 6x to find district-level APIs)
        candidates = self.search(query, top_k=top_k * 6, include_metadata=True)
        
        if not required_filters:
            return candidates[:top_k]
        
        # Filter by required filters
        filtered = []
        for result in candidates:
            if "metadata" in result:
                filter_mapping = result["metadata"].get("filter_mapping", {})
                # Check if all required filters are available
                if all(f in filter_mapping for f in required_filters):
                    filtered.append(result)
                    if len(filtered) >= top_k:
                        break
        
        return filtered


# ------------------------------------------------------------------
# Test function
# ------------------------------------------------------------------
if __name__ == "__main__":
    rag = HybridRAG()
    
    test_queries = [
        "cotton production in Maharashtra",
        "rice prices in Kerala",
        "rainfall data for Punjab"
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print('='*60)
        results = rag.search(query, top_k=3)
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result['title'][:80]}")
            print(f"   Score: {result['score']:.3f} (V:{result['vector_score']:.3f}, B:{result['bm25_score']:.3f})")
            print(f"   Filters: {', '.join(result['api_filters'][:5])}")
