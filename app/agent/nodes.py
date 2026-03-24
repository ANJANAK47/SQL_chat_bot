"""
Agent Nodes - Robust Implementation
"""

from typing import Dict, Any
from langchain_ollama import OllamaLLM
from app.config import OLLAMA_BASE_URL, LLM_MODEL
from app.agent.state import AgentState, update_state
from app.mcp_tools.sql_generator import get_sql_generator
from app.mcp_tools.sql_validator import get_sql_validator
from app.mcp_tools.sql_executor import get_sql_executor
from app.mcp_tools.anomaly_detector import get_anomaly_detector

# ============================================
# LLM INSTANCES
# ============================================
_llm = None

def get_llm():
    """Single LLM instance with balanced temperature."""
    global _llm
    if _llm is None:
        _llm = OllamaLLM(
            base_url=OLLAMA_BASE_URL,
            model=LLM_MODEL,
            temperature=0.3  # Balanced: not too creative, not too rigid
        )
    return _llm


# ============================================
# TOOL INSTANCES
# ============================================
_tools = None

def get_tools():
    """Get all database tools."""
    global _tools
    if _tools is None:
        _tools = {
            'sql_generator': get_sql_generator(),
            'sql_validator': get_sql_validator(),
            'sql_executor': get_sql_executor(),
            'anomaly_detector': get_anomaly_detector()
        }
    return _tools


# ============================================
# SMART QUESTION CLASSIFIER (Hybrid: Keywords + LLM)
# ============================================

# Strong database indicators - if present, definitely database
DB_STRONG_KEYWORDS = [
    'student', 'students', 'course', 'courses', 'instructor', 'instructors',
    'grade', 'grades', 'attendance', 'enrollment', 'enrollments',
    'marks', 'gpa', 'semester', 'department', 'departments',
    'computer science', 'electronics', 'mechanical',
    'failing', 'at-risk', 'at risk'
]

# Names that might be in our database
DB_NAME_PATTERNS = [
    'derek', 'rivera', 'john', 'smith', 'sarah', 'johnson', 'mike', 'brown',
    'laura', 'turner', 'amber', 'cook', 'emily', 'david', 'james', 'emma'
]

# Action words that suggest database query when combined with context
DB_ACTION_KEYWORDS = [
    'show', 'list', 'find', 'get', 'display', 'fetch', 'retrieve',
    'how many', 'count', 'total', 'average', 'who is', 'who are',
    'which', 'what are the'
]

def classify_question(question: str, chat_history: list = None) -> dict:
    """
    Hybrid classification: Keywords first, LLM for edge cases.
    This is faster and more reliable.
    """
    q_lower = question.lower().strip()
    
    # Empty question = chat
    if not q_lower:
        return {"type": "chat", "confidence": "high"}
    
    # Step 0: Exclude common non-database sentences containing "student"
    # These are phrases where "student" is used metaphorically or in general context
    non_db_patterns = [
        'i am a student', 'as a student', 'student of life', 'student went',
        'student came', 'student said', 'student walked', 'student is learning',
        'good student', 'bad student', 'be a student', 'become a student'
    ]
    for pattern in non_db_patterns:
        if pattern in q_lower:
            return {"type": "chat", "confidence": "high"}
    
    # Step 1: Check for STRONG database keywords (fast path)
    for keyword in DB_STRONG_KEYWORDS:
        if keyword in q_lower:
            return {"type": "database", "confidence": "high"}
    
    # Step 2: Check for name patterns (might be asking about a person)
    for name in DB_NAME_PATTERNS:
        if name in q_lower:
            return {"type": "database", "confidence": "high"}
    
    # Step 3: Check for action + context patterns
    has_action = any(action in q_lower for action in DB_ACTION_KEYWORDS)
    
    # If it has action words AND mentions id/record/data, it's database
    if has_action and any(word in q_lower for word in ['id', 'record', 'data', 'detail']):
        return {"type": "database", "confidence": "medium"}
    
    # Step 4: Check chat history for context (follow-up questions)
    if chat_history and len(chat_history) > 0:
        # Look at last assistant response
        for msg in reversed(chat_history[-4:]):
            if msg.get('role') == 'assistant':
                last_response = msg.get('content', '').lower()
                # If last response was about database, this might be follow-up
                if any(kw in last_response for kw in ['student', 'course', 'grade', 'record']):
                    # Check if current question seems like follow-up
                    followup_words = ['his', 'her', 'their', 'this', 'that', 'more', 'also', 'and', 'what about']
                    if any(fw in q_lower for fw in followup_words):
                        return {"type": "database", "confidence": "medium"}
                break
    
    # Step 5: Default to chat for everything else
    # (greetings, general questions, teaching requests, etc.)
    return {"type": "chat", "confidence": "high"}


def is_anomaly_question(question: str) -> bool:
    """Check if question is about finding problems/anomalies."""
    keywords = ['failing', 'failed', 'risk', 'problem', 'bad', 'poor', 'unusual', 
                'anomaly', 'worst', 'low', 'absent', 'missing', 'dropping']
    q_lower = question.lower()
    return any(kw in q_lower for kw in keywords)


# ============================================
# MAIN AGENT NODE
# ============================================
def smart_agent_node(state: AgentState) -> AgentState:
    """Main agent that routes to appropriate handler."""
    question = state['question']
    chat_history = state.get('chat_history', [])
    
    # Step 1: Classify the question using LLM
    classification = classify_question(question, chat_history)
    
    # Step 2: Route to appropriate handler
    if classification['type'] == 'database':
        return handle_database_question(state, question, chat_history)
    else:
        return handle_general_chat(state, question, chat_history)


# ============================================
# GENERAL CHAT HANDLER
# ============================================
def handle_general_chat(state: AgentState, question: str, chat_history: list) -> AgentState:
    """Handle general conversation like ChatGPT."""
    llm = get_llm()
    
    # Build history context
    history_text = ""
    if chat_history:
        for msg in chat_history[-6:]:
            role = "User" if msg.get('role') == 'user' else "Assistant"
            history_text += f"{role}: {msg.get('content', '')[:300]}\n"
    
    prompt = f"""You are a friendly, helpful AI assistant. Have a natural conversation.

Previous conversation:
{history_text}

User: {question}

Respond naturally and helpfully. If the user asks you to teach or explain something, do it well.
If they greet you, greet back warmly.

Your response:"""

    try:
        response = llm.invoke(prompt)
        return update_state(state, 
            current_step="complete", 
            response=response.strip(),
            is_complete=True
        )
    except Exception as e:
        return update_state(state,
            current_step="complete",
            response="Hello! I'm here to help. Ask me anything!",
            is_complete=True
        )


# ============================================
# DATABASE QUESTION HANDLER
# ============================================
def handle_database_question(state: AgentState, question: str, chat_history: list) -> AgentState:
    """Handle questions that need database access."""
    tools = get_tools()
    llm = get_llm()
    
    # Build context from history for follow-up questions
    history_context = ""
    last_result = None
    if chat_history:
        for msg in chat_history[-4:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')[:500]
            history_context += f"{role}: {content}\n"
            # Track last assistant response for context
            if role == 'assistant':
                last_result = content

    # ========== STEP 1: GENERATE SQL ==========
    # Give the SQL generator full context including history
    full_question = question
    if history_context:
        full_question = f"Previous context:\n{history_context}\n\nCurrent question: {question}"
    
    try:
        sql_result = tools['sql_generator'].generate(full_question)
        if not sql_result['success']:
            return update_state(state,
                current_step="complete",
                response=f"I couldn't understand that query. Could you rephrase it?",
                is_complete=True
            )
        sql_query = sql_result['query']
    except Exception as e:
        return update_state(state,
            current_step="complete",
            response=f"Error understanding query: {str(e)}",
            is_complete=True
        )

    # ========== STEP 2: VALIDATE SQL ==========
    validation = tools['sql_validator'].validate(sql_query)
    if not validation['is_valid']:
        return update_state(state,
            current_step="complete",
            response=f"I generated an unsafe query. Please try a different question.",
            sql_query=sql_query,
            is_complete=True
        )

    # ========== STEP 3: EXECUTE SQL ==========
    try:
        exec_result = tools['sql_executor'].execute(sql_query)
        if not exec_result['success']:
            return update_state(state,
                current_step="complete",
                response=f"Database error: {exec_result.get('error', 'Unknown')}",
                sql_query=sql_query,
                is_complete=True
            )
        query_results = exec_result['data']
    except Exception as e:
        return update_state(state,
            current_step="complete",
            response=f"Database error: {str(e)}",
            sql_query=sql_query,
            is_complete=True
        )

    # ========== STEP 4: CHECK FOR ANOMALIES ==========
    anomalies = None
    if is_anomaly_question(question):
        try:
            anomaly_result = tools['anomaly_detector'].detect_combined_anomalies()
            if anomaly_result['success']:
                anomalies = anomaly_result['anomalies']
        except:
            pass

    # ========== STEP 5: FORMAT RESPONSE ==========
    response = format_database_response(question, query_results, anomalies, llm)

    return update_state(state,
        current_step="complete",
        response=response,
        sql_query=sql_query,
        query_results=query_results,
        anomalies=anomalies,
        is_complete=True
    )


# ============================================
# RESPONSE FORMATTER
# ============================================
def format_database_response(question: str, results: list, anomalies: list, llm) -> str:
    """Format database results into a clean response."""
    
    if not results or len(results) == 0:
        return "No matching records found in the database."
    
    num_results = len(results)
    
    # For small result sets (1-5), show all data directly
    if num_results <= 5:
        data_text = ""
        for i, row in enumerate(results):
            if isinstance(row, dict):
                row_str = ", ".join([f"{k}: {v}" for k, v in row.items()])
            else:
                row_str = str(row)
            data_text += f"• {row_str}\n"
        
        # Simple, direct response
        if num_results == 1:
            intro = "Here's the information I found:\n\n"
        else:
            intro = f"Found {num_results} records:\n\n"
        
        response = intro + data_text
    
    else:
        # For larger result sets, summarize
        sample_data = ""
        for i, row in enumerate(results[:5]):
            if isinstance(row, dict):
                row_str = ", ".join([f"{k}: {v}" for k, v in row.items()])
            else:
                row_str = str(row)
            sample_data += f"• {row_str}\n"
        
        response = f"Found {num_results} records. Here are the first 5:\n\n{sample_data}"
        if num_results > 5:
            response += f"\n... and {num_results - 5} more."
    
    # Add anomaly information if present
    if anomalies and len(anomalies) > 0:
        response += f"\n\n⚠️ **At-Risk Students Detected ({len(anomalies)}):**\n"
        for a in anomalies[:5]:
            name = a.get('name', 'Unknown')
            avg = a.get('avg_marks', 'N/A')
            response += f"• {name} (avg: {avg})\n"
    
    return response.strip()


# ============================================
# ROUTER (for workflow)
# ============================================
def route_after_agent(state: AgentState) -> str:
    """Simple router - always ends after agent."""
    return "end"
