"""
SQL Validator - Validates generated SQL for safety and correctness
"""

from typing import Dict, List
from app.database import get_all_tables

class SQLValidator:
    """Validates SQL queries before execution"""
    
    # Dangerous keywords that could modify/delete data
    DANGEROUS_KEYWORDS = [
        'DROP', 'DELETE', 'TRUNCATE', 'UPDATE', 'INSERT',
        'ALTER', 'CREATE', 'GRANT', 'REVOKE', 'EXEC',
        'EXECUTE', 'SHUTDOWN', 'KILL'
    ]
    
    # Allowed keywords for safe queries
    ALLOWED_KEYWORDS = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT',
                        'INNER', 'OUTER', 'ON', 'AND', 'OR', 'ORDER', 'BY',
                        'GROUP', 'HAVING', 'LIMIT', 'OFFSET', 'AS', 'DISTINCT',
                        'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'LIKE', 'IN',
                        'BETWEEN', 'IS', 'NULL', 'NOT', 'ASC', 'DESC', 'CASE',
                        'WHEN', 'THEN', 'ELSE', 'END', 'CAST', 'COALESCE']
    
    def __init__(self):
        """Initialize validator with list of valid tables"""
        self.valid_tables = []
        self._load_valid_tables()
    
    def _load_valid_tables(self):
        """Load valid table names from database"""
        try:
            self.valid_tables = get_all_tables()
        except Exception as e:
            print(f"Warning: Could not load tables: {e}")
            self.valid_tables = []
    
    def validate(self, sql: str) -> Dict:
        """
        Validate SQL query for safety and correctness
        
        Args:
            sql: The SQL query to validate
            
        Returns:
            Dict with 'is_valid', 'errors', and 'warnings'
        """
        errors = []
        warnings = []
        
        if not sql or not sql.strip():
            return {
                "is_valid": False,
                "errors": ["Empty SQL query"],
                "warnings": []
            }
        
        sql_upper = sql.upper().strip()
        
        # Check 1: Must start with SELECT
        if not sql_upper.startswith('SELECT'):
            errors.append("Query must start with SELECT - only read operations allowed")
        
        # Check 2: No dangerous keywords
        for keyword in self.DANGEROUS_KEYWORDS:
            if keyword in sql_upper.split():
                errors.append(f"Dangerous keyword '{keyword}' detected - not allowed")
        
        # Check 3: Check for SQL injection patterns
        injection_patterns = [
            '--',      # Comment injection
            ';',       # Multiple statement injection
            '/*',      # Block comment
            '*/',      # Block comment end
            'UNION',   # Union injection
            '0x',      # Hex injection
            'CHAR(',   # Character encoding injection
        ]
        
        for pattern in injection_patterns:
            if pattern in sql_upper:
                warnings.append(f"Potentially unsafe pattern '{pattern}' detected")
        
        # Check 4: Verify table names exist
        if self.valid_tables:
            # Extract table names from query (simple extraction)
            words = sql.replace(',', ' ').replace('(', ' ').replace(')', ' ').split()
            
            # Look for words after FROM or JOIN
            for i, word in enumerate(words):
                if word.upper() in ['FROM', 'JOIN']:
                    if i + 1 < len(words):
                        table_name = words[i + 1].strip('`"\'').lower()
                        if table_name not in [t.lower() for t in self.valid_tables]:
                            if not table_name.upper() in self.ALLOWED_KEYWORDS:
                                warnings.append(f"Table '{table_name}' may not exist")
        
        # Check 5: Basic syntax validation
        if 'SELECT' in sql_upper and 'FROM' not in sql_upper:
            # Allow SELECT without FROM for simple expressions
            if '*' in sql:
                errors.append("SELECT * requires a FROM clause")
        
        is_valid = len(errors) == 0
        
        return {
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "sql": sql
        }
    
    def get_validation_summary(self, validation_result: Dict) -> str:
        """Get a human-readable summary of validation"""
        if validation_result["is_valid"]:
            summary = "✅ SQL query is valid and safe to execute"
            if validation_result["warnings"]:
                summary += f"\n⚠️ Warnings: {', '.join(validation_result['warnings'])}"
        else:
            summary = "❌ SQL query failed validation"
            summary += f"\n🚫 Errors: {', '.join(validation_result['errors'])}"
            if validation_result["warnings"]:
                summary += f"\n⚠️ Warnings: {', '.join(validation_result['warnings'])}"
        
        return summary


# Singleton instance
_sql_validator_instance = None

def get_sql_validator() -> SQLValidator:
    """Get singleton SQLValidator instance"""
    global _sql_validator_instance
    if _sql_validator_instance is None:
        _sql_validator_instance = SQLValidator()
    return _sql_validator_instance


# Test the validator
if __name__ == "__main__":
    validator = get_sql_validator()
    
    # Test cases
    test_queries = [
        "SELECT * FROM students WHERE department = 'Computer Science'",
        "SELECT name, email FROM students",
        "DELETE FROM students WHERE id = 1",
        "SELECT * FROM students; DROP TABLE students;",
        "SELECT COUNT(*) FROM grades WHERE marks < 50",
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        result = validator.validate(query)
        print(validator.get_validation_summary(result))

