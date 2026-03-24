"""
Table Search Tool.
Uses vector similarity to find relevant tables for a query.
"""

from typing import Dict, Any, List
from app.database import get_all_tables, get_table_schema, get_table_sample
from app.embeddings.embedder import get_embedder
from app.embeddings.vector_store import get_vector_store


class TableSearch:
    
    def __init__(self):
        self.embedder = get_embedder()
        self.vector_store = get_vector_store()
        self.tables_indexed = False
        self._index_tables()

    def _index_tables(self):
        try:
            tables = get_all_tables()
            if not tables:
                print("No tables found in database")
                return

            table_descriptions = []
            metadata_list = []

            for table in tables:
                schema = get_table_schema(table)
                columns = [col['Field'] for col in schema]

                description = f"Table {table} contains columns: {', '.join(columns)}"
                table_descriptions.append(description)

                metadata_list.append({
                    "table": table, 
                    "columns": columns, 
                    "description": description
                })

            # Outside loop - add all at once!
            self.vector_store.add_texts(table_descriptions, metadata_list)
            self.tables_indexed = True
            print(f"Indexed {len(tables)} tables for search")

        except Exception as e:
            print(f"Error indexing tables: {e}")

    def search(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        try:
            if not self.tables_indexed:
                return {
                    "success": False,
                    "error": "Tables not indexed",
                    "tables": []
                }

            results = self.vector_store.search(query, top_k)

            tables = []
            for result in results:
                tables.append({
                    "table": result['metadata']['table'],
                    "columns": result['metadata']['columns'],
                    "relevance_score": result['score']
                })
            
            return {
                "success": True,
                "query": query,
                "tables": tables,
                "count": len(tables)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tables": []
            }

    def get_all_tables_info(self) -> Dict[str, Any]:
        try:
            tables = get_all_tables()
            table_info = []
            
            for table in tables:
                schema = get_table_schema(table)
                table_info.append({
                    "table": table,
                    "columns": [col['Field'] for col in schema],
                    "column_count": len(schema)
                })
            
            # Outside loop - return after processing all tables!
            return {
                "success": True,
                "tables": table_info,
                "total_tables": len(tables)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


# ============================================
# SINGLETON INSTANCE
# ============================================
_table_search_instance = None

def get_table_search() -> TableSearch:
    global _table_search_instance
    if _table_search_instance is None:
        _table_search_instance = TableSearch()
    return _table_search_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing Table Search...\n")
    
    searcher = get_table_search()
    
    # Test 1: Search for grade-related tables
    print("=" * 50)
    print("Test 1: Search for 'student grades'")
    print("=" * 50)
    result = searcher.search("Which students have low grades?")
    print(f"Success: {result['success']}")
    if result.get('tables'):
        print("Relevant tables:")
        for t in result['tables']:
            print(f"  - {t['table']} (score: {t['relevance_score']:.4f})")
    
    # Test 2: Search for attendance
    print("\n" + "=" * 50)
    print("Test 2: Search for 'attendance'")
    print("=" * 50)
    result = searcher.search("Show me student attendance records")
    print(f"Success: {result['success']}")
    if result.get('tables'):
        print("Relevant tables:")
        for t in result['tables']:
            print(f"  - {t['table']} (score: {t['relevance_score']:.4f})")
    
    # Test 3: Get all tables
    print("\n" + "=" * 50)
    print("Test 3: Get all tables summary")
    print("=" * 50)
    result = searcher.get_all_tables_info()
    print(f"Total tables: {result.get('total_tables', 0)}")
    if result.get('tables'):
        for t in result['tables']:
            print(f"  - {t['table']}: {len(t['columns'])} columns")
