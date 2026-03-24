"""
SQL Executor Tool.
Executes validated SQL queries against the database.
"""

from typing import Dict, Any, List
import pandas as pd
from app.database import execute_query
from app.mcp_tools.sql_validator import get_sql_validator


class SQLExecutor:
    
    def __init__(self):
        self.validator = get_sql_validator()
    
    def execute(self, sql: str, validate: bool = True) -> Dict[str, Any]:
        try:
            # Step 1: Validate if requested
            if validate:
                validation = self.validator.validate(sql)
                if not validation['is_valid']:
                    return {
                        "success": False,
                        "data": None,
                        "row_count": 0,
                        "error": f"Validation failed: {validation['errors']}",
                        "query": sql
                    }
            
            # Step 2: Execute the query
            results = execute_query(sql)
            
            # Step 3: Return results
            return {
                "success": True,
                "data": results,
                "row_count": len(results),
                "error": None,
                "query": sql
            }
            
        except Exception as e:
            return {
                "success": False,
                "data": None,
                "row_count": 0,
                "error": str(e),
                "query": sql
            }

    def execute_and_format(self, sql: str) -> Dict[str, Any]:
        result = self.execute(sql)
        if result['success'] and result['data']:
            df = pd.DataFrame(result['data'])
            result['formatted_table'] = df.to_string(index=False)
            result['columns'] = list(df.columns)
        else:
            result['formatted_table'] = "No data"
            result['columns'] = []
        return result

    def get_sample_data(self, table_name: str, limit: int = 5) -> Dict[str, Any]:
        sql = f"SELECT * FROM {table_name} LIMIT {limit}"
        return self.execute(sql, validate=False)


# ============================================
# SINGLETON INSTANCE
# ============================================
_sql_executor_instance = None

def get_sql_executor() -> SQLExecutor:
    global _sql_executor_instance
    if _sql_executor_instance is None:
        _sql_executor_instance = SQLExecutor()
    return _sql_executor_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing SQL Executor...\n")
    
    executor = get_sql_executor()
    
    # Test 1: Valid query
    print("Test 1: Valid SELECT query")
    result = executor.execute_and_format("SELECT * FROM students LIMIT 5")
    print(f"Success: {result['success']}")
    print(f"Row count: {result['row_count']}")
    if result['success']:
        print(f"Columns: {result['columns']}")
        print(f"\n{result['formatted_table']}\n")
    
    # Test 2: Invalid query (dangerous)
    print("\nTest 2: Dangerous DELETE query")
    result = executor.execute("DELETE FROM students")
    print(f"Success: {result['success']}")
    print(f"Error: {result['error']}\n")
    
    # Test 3: Query with JOIN
    print("Test 3: JOIN query")
    sql = """
    SELECT s.name, g.marks, g.grade_letter 
    FROM students s 
    JOIN grades g ON s.student_id = g.student_id 
    LIMIT 5
    """
    result = executor.execute_and_format(sql)
    print(f"Success: {result['success']}")
    if result['success']:
        print(f"\n{result['formatted_table']}")
