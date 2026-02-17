import os
import numpy as np
import pickle
import logging
from typing import List, Tuple, Optional, Dict, Any
import faiss
from sklearn.neighbors import NearestNeighbors

logger = logging.getLogger(__name__)

class FaissVectorDB:
    
    def __init__(self, dim: int = 512, index_path: Optional[str] = None):
        self.dim = dim
        self.index_path = index_path
        self.id_to_idx: Dict[str, int] = {}
        self.idx_to_id: List[str] = []
        
        # Initialize FAISS index (Inner Product = cosine similarity on normalized vectors)
        self.index = faiss.IndexFlatIP(dim)
        
        if index_path and os.path.exists(index_path):
            self.load(index_path)
    
    def upsert(self, id: str, vector: np.ndarray) -> None:
        """Insert or update a vector"""
        v = np.asarray(vector, dtype='float32').reshape(1, -1)
        
        # Normalize for cosine similarity
        faiss.normalize_L2(v)
        
        # Check if ID exists (would need to delete in real implementation)
        # For simplicity, add (in production, use ID mapping)
        if id in self.id_to_idx:
            logger.warning(f"ID {id} already exists. Consider using delete+upsert")
        
        self.idx_to_id.append(id)
        self.id_to_idx[id] = len(self.idx_to_id) - 1
        self.index.add(v)
    
    def upsert_batch(self, items: List[Tuple[str, np.ndarray]]) -> None:
        """Insert multiple vectors at once"""
        vectors = []
        ids = []
        
        for id, vector in items:
            v = np.asarray(vector, dtype='float32').reshape(1, -1)
            vectors.append(v)
            ids.append(id)
        
        if not vectors:
            return
        
        all_vectors = np.vstack(vectors)
        faiss.normalize_L2(all_vectors)
        
        start_idx = len(self.idx_to_id)
        for i, id in enumerate(ids):
            self.idx_to_id.append(id)
            self.id_to_idx[id] = start_idx + i
        
        self.index.add(all_vectors)
    
    def search(self, vector: np.ndarray, k: int = 10) -> List[Tuple[str, float]]:
        """Search for k nearest neighbors"""
        if self.index.ntotal == 0:
            return []
        
        v = np.asarray(vector, dtype='float32').reshape(1, -1)
        faiss.normalize_L2(v)
        
        # Search (k can't exceed total)
        k = min(k, self.index.ntotal)
        scores, indices = self.index.search(v, k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.idx_to_id):
                results.append((self.idx_to_id[idx], float(score)))
        
        return results
    
    def delete(self, id: str) -> bool:
        """Delete a vector by ID (requires rebuilding index)"""
        
        if id not in self.id_to_idx:
            return False
        
        logger.warning("Delete not directly supported. Consider rebuilding index.")
        return False
    
    def save(self, path: str) -> None:
        """Save index to disk"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, path)
        
        # Save ID mappings
        mapping_path = path + ".mapping"
        with open(mapping_path, 'wb') as f:
            pickle.dump({
                'id_to_idx': self.id_to_idx,
                'idx_to_id': self.idx_to_id
            }, f)
        
        logger.info(f"Saved index to {path} with {len(self.idx_to_id)} vectors")
    
    def load(self, path: str) -> None:
        """Load index from disk"""
        if not os.path.exists(path):
            logger.error(f"Index file {path} not found")
            return
        
        # Load FAISS index
        self.index = faiss.read_index(path)
        
        # Load ID mappings
        mapping_path = path + ".mapping"
        if os.path.exists(mapping_path):
            with open(mapping_path, 'rb') as f:
                mappings = pickle.load(f)
                self.id_to_idx = mappings['id_to_idx']
                self.idx_to_id = mappings['idx_to_id']
        
        logger.info(f"Loaded index from {path} with {self.index.ntotal} vectors")
    
    def get_total_count(self) -> int:
        """Get total number of vectors"""
        return self.index.ntotal