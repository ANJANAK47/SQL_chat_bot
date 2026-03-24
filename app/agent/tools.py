from typing import Dict, Any, List
from langchain_core.tools import tool
from app.mcp_tools.table_search import get_table_search
from app.mcp_tools.sql_generator import get_sql_generator
from app.mcp_tools.sql_validator import get_sql_validator
from app.mcp_tools.sql_executor import get_sql_executor
from app.mcp_tools.anomaly_detector import get_anomaly_detector

@tool
def search_tables(query: str) -> Dict[str, Any]:
    """Search for database tables relevant to the user's question."""
    table_search = get_table_search()
    return table_search.search(query, top_k=3)

@tool
def generate_sql(question: str) -> Dict[str, Any]:
    """Generate a SQL query from a natural language question."""
    sql_generator = get_sql_generator()
    return sql_generator.generate(question)

@tool
def validate_sql(sql_query: str) -> Dict[str, Any]:
    """Validate a SQL query for safety and correctness."""
    sql_validator = get_sql_validator()
    return sql_validator.validate(sql_query)

@tool 
def execute_sql(sql_query: str) -> Dict[str, Any]:
    """Execute a validated SQL query and return results."""
    sql_executor = get_sql_executor()
    return sql_executor.execute(sql_query)

@tool
def detect_anomalies(anomaly_type: str = "combined") -> Dict[str, Any]:
    """Detect unusual patterns in student data using ML."""
    anomaly_detector = get_anomaly_detector()
    if anomaly_type == "grade":
        return anomaly_detector.detect_grade_anomalies()
    elif anomaly_type == "attendance":
        return anomaly_detector.detect_attendance_anomalies()
    else:
        return anomaly_detector.detect_combined_anomalies()

@tool
def get_student_risk(student_id: int) -> Dict[str, Any]:
    """Get a detailed risk report for a specific student."""
    anomaly_detector = get_anomaly_detector()
    return anomaly_detector.get_student_risk_report(student_id)

def get_all_tools() -> List:
    """
    Returns a list of all available tools for the agent.
    """
    return [
        search_tables,
        generate_sql,
        validate_sql,
        execute_sql,
        detect_anomalies,
        get_student_risk
    ]

if __name__ == "__main__":
    print("Testing Agent Tools...\n")
    
    # Get all tools
    tools = get_all_tools()
    print(f"Available tools: {len(tools)}")
    
    for t in tools:
        print(f"  - {t.name}: {t.description[:50]}...")
    
    print("\n" + "=" * 50)
    print("Test 1: Search Tables")
    print("=" * 50)
    result = search_tables.invoke({"query": "student grades"})
    print(f"Success: {result.get('success')}")
    print(f"Tables found: {len(result.get('tables', []))}")
    
    print("\n" + "=" * 50)
    print("Test 2: Detect Anomalies")
    print("=" * 50)
    result = detect_anomalies.invoke({"anomaly_type": "combined"})
    print(f"Success: {result.get('success')}")
    print(f"Anomalies found: {result.get('anomaly_count', 0)}")
    
    print("\nTools module loaded successfully!")

