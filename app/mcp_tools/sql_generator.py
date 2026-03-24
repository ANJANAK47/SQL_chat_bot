"""
SQL Generator Tool.
Converts natural language questions to SQL queries using LLM.
"""

from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from typing import Dict, Any, List
from app.config import OLLAMA_BASE_URL, LLM_MODEL
from app.database import get_database_schema, get_table_sample


class SQLGenerator:

    def __init__(self):
        self.llm = OllamaLLM(
            base_url=OLLAMA_BASE_URL, 
            model=LLM_MODEL, 
            temperature=0
        )
        self.prompt = PromptTemplate(
            input_variables=["schema", "question"],
            template="""You are a MySQL expert. Generate a SIMPLE SQL query.

DATABASE SCHEMA:
{schema}

TABLES:
1. students (student_id, name, email, department, enrollment_date, status)
2. courses (course_id, course_name, course_code, credits, department, semester)
3. instructors (instructor_id, instructor_name, email, department)
4. enrollments (enrollment_id, student_id, course_id, enrollment_date, status)
5. grades (grade_id, student_id, course_id, marks, grade_letter, exam_type, exam_date)
6. attendance (attendance_id, student_id, course_id, attendance_date, status)

CRITICAL RULES:
1. Return ONLY the SQL query - no explanations, no markdown
2. Use SIMPLE queries - avoid complex JOINs unless absolutely needed
3. For questions about a person by name → query students table directly
4. For questions by ID → query the relevant table directly
5. Never use DELETE, DROP, UPDATE, or INSERT

COMMON PATTERNS (use these!):
- "who is [Name]" → SELECT * FROM students WHERE name = '[Name]'
- "student id 30" → SELECT * FROM students WHERE student_id = 30
- "how many students" → SELECT COUNT(*) FROM students
- "all students" → SELECT * FROM students
- "all courses" → SELECT * FROM courses
- "[Name]'s grades" → SELECT s.name, g.marks, g.grade_letter FROM students s JOIN grades g ON s.student_id = g.student_id WHERE s.name = '[Name]'
- "failing students" → SELECT s.name, g.marks, c.course_name FROM students s JOIN grades g ON s.student_id = g.student_id JOIN courses c ON g.course_id = c.course_id WHERE g.marks < 50
- "department of student" → SELECT name, department FROM students WHERE student_id = [id]

USER QUESTION: {question}

SQL QUERY:"""
        )

    def _get_schema_string(self) -> str:
        schema = get_database_schema()
        schema_str = ""

        for table_name, columns in schema.items():
            schema_str += f"\nTable: {table_name}\n"
            schema_str += "Columns:\n"
            for col in columns:
                col_name = col.get('Field', '')
                col_type = col.get('Type', '')
                schema_str += f"  - {col_name} ({col_type})\n"

        return schema_str

    def generate(self, question: str) -> Dict[str, Any]:
        try:
            schema_str = self._get_schema_string()
            formatted_prompt = self.prompt.format(
                schema=schema_str, 
                question=question
            )
            response = self.llm.invoke(formatted_prompt)
            sql_query = self._clean_sql(response)
            return {
                "success": True,
                "query": sql_query,
                "question": question,
                "error": None
            }

        except Exception as e:
            return {
                "success": False,
                "query": None,
                "question": question,
                "error": str(e)
            }

    def _clean_sql(self, sql: str) -> str:
        sql = sql.strip()
        if sql.startswith("```sql"):
            sql = sql[6:]
        if sql.startswith("```"):
            sql = sql[3:]
        if sql.endswith("```"):
            sql = sql[:-3]

        sql = " ".join(sql.split())
        return sql.strip()


# ============================================
# SINGLETON INSTANCE
# ============================================
_sql_generator_instance = None

def get_sql_generator() -> SQLGenerator:
    global _sql_generator_instance
    if _sql_generator_instance is None:
        _sql_generator_instance = SQLGenerator()
    return _sql_generator_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing SQL Generator...")
    print("Make sure Ollama is running with llama3.2 model!\n")
    
    generator = get_sql_generator()
    
    # Test questions
    questions = [
        "Show all students",
        "Find students with grades below 50",
        "Which students have the most absences?",
        "List all courses in Computer Science department"
    ]
    
    for q in questions:
        print(f"Question: {q}")
        result = generator.generate(q)
        if result["success"]:
            print(f"SQL: {result['query']}\n")
        else:
            print(f"Error: {result['error']}\n")
