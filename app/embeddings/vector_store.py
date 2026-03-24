import faiss
import numpy as np
import os 
import pickle 
from typing import List, Dict, Any, Tuple
from app.config import VECTOR_STORE_PATH
from app.embeddings.embedder import get_embedder

class VectorStore:

    def __init__(self):
        self.embedder = get_embedder()
        self.dimension = self.embedder.get_dimension()
        self.index = None
        self.metadata = []
        self._initialize_index()

    def _initialize_index(self):
        self.index = faiss.IndexFlatL2(self.dimension)
        self.metadata =[]

    def add_texts(self, texts: List[str], metadata_list: List[Dict[str, Any]]= None):
        embeddings = self.embedder.embed_texts(texts)
        self.index.add(embeddings.astype('float32'))
        if metadata_list:
            self.metadata.extend(metadata_list)
        else:
            for text in texts:
                self.metadata.append({"text": text})

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_vector = self.embedder.embed_texts([query]).astype('float32')
        distances, indices = self.index.search(query_vector, top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx <len(self.metadata) and idx >=0:
                result = {
                    "metadata": self.metadata[idx],
                    "score": float(distances[0][i]),
                    "index": int(idx)
                }
                results.append(result)
        return results

    def save(self, path: str = VECTOR_STORE_PATH):
        os.makedirs(path, exist_ok=True)
        index_path = os.path.join(path, "index.faiss")
        faiss.write_index(self.index, index_path)

        metadata_path = os.path.join(path, "metadata.pkl")
        with open(metadata_path, 'wb') as f:
            pickle.dump(self.metadata, f)
            print(f"Vector store saved to {path}")

    def load(self, path: str = VECTOR_STORE_PATH) ->bool:

        index_path = os.path.join(path, "index.faiss")
        metadata_path = os.path.join(path, "metadata.pkl")
        if not os.path.exists(index_path) or not os.path.exists(metadata_path):
            print(f"Vector store not found at {path}")
            return False

        self.index = faiss.read_index(index_path)
        with open(metadata_path, 'rb') as f:
            self.metadata = pickle.load(f)
            print(f"Total vectors: {self.index.ntotal}")

        return True

    def get_count(self) -> int:
        return self.index.ntotal

_vector_store_instance = None

def get_vector_store() -> VectorStore:
    global _vector_store_instance
    if _vector_store_instance is None:
        _vector_store_instance = VectorStore()
    return _vector_store_instance


if __name__ == "__main__":
    print("Testing Vector Store...")
    
    # Create vector store
    store = get_vector_store()
    
    # Add some table descriptions
    table_info = [
        "students table contains student_id, name, email, department, enrollment_date",
        "courses table contains course_id, course_name, course_code, credits, department",
        "grades table contains student_id, course_id, marks, grade_letter, exam_type",
        "attendance table contains student_id, course_id, attendance_date, status",
        "enrollments table contains student_id, course_id, enrollment_date, status",
        "instructors table contains instructor_id, instructor_name, email, department"
    ]
    
    metadata = [
        {"table": "students", "type": "table_info"},
        {"table": "courses", "type": "table_info"},
        {"table": "grades", "type": "table_info"},
        {"table": "attendance", "type": "table_info"},
        {"table": "enrollments", "type": "table_info"},
        {"table": "instructors", "type": "table_info"}
    ]
    
    # Add to store
    store.add_texts(table_info, metadata)
    print(f"\nAdded {store.get_count()} vectors")
    
    # Test search
    query = "Which students have low marks?"
    results = store.search(query, top_k=3)
    
    print(f"\nQuery: '{query}'")
    print("Top 3 results:")
    for i, result in enumerate(results, 1):
        print(f"  {i}. {result['metadata']['table']} (score: {result['score']:.4f})")
