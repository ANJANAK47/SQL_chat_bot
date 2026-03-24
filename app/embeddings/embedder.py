
# ============================================
# IMPORTS
# ============================================
from sentence_transformers import SentenceTransformer  # The embedding model
from typing import List, Union                          # Type hints
import numpy as np                                      # For array operations
from app.config import EMBEDDING_MODEL                  # Our model name


# ============================================
# EMBEDDER CLASS
# ============================================
class Embedder:
    
    def __init__(self, model_name: str = EMBEDDING_MODEL):
    
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
    

    
    def embed_texts(self, texts: List[str]) -> np.ndarray:

        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings
    
    def get_dimension(self) -> int:
        return self.dimension


# ============================================
# SINGLETON INSTANCE
# ============================================
_embedder_instance = None

def get_embedder() -> Embedder:
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = Embedder()
    return _embedder_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    # Test the embedder
    embedder = get_embedder()
    
    # Test single text
    text = "Find students with low grades"
    vector = embedder.embed_text(text)
    print(f"\nText: '{text}'")
    print(f"Vector shape: {vector.shape}")
    print(f"First 5 values: {vector[:5]}")
    
    # Test multiple texts
    texts = [
        "Show all students",
        "Display student grades",
        "Find failing students"
    ]
    vectors = embedder.embed_texts(texts)
    print(f"\n{len(texts)} texts converted to vectors")
    print(f"Vectors shape: {vectors.shape}")
