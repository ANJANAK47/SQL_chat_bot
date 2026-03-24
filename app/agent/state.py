"""
Agent State Definition.
Defines the state that flows through the LangGraph agent.
"""

from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import MessagesState


class AgentState(TypedDict):
    
    question: str
    chat_history: List[Dict[str, str]]
    current_step: str
    relevant_tables: List[Dict[str, Any]]
    sql_query: Optional[str]
    sql_valid: bool
    sql_errors: List[str]
    query_results: Optional[List[Dict[str, Any]]]
    query_success: bool
    anomalies: Optional[List[Dict[str, Any]]]
    response: str
    error: Optional[str]
    retry_count: int
    is_complete: bool


def create_initial_state(question: str, chat_history: List[Dict[str, Any]] = None) -> AgentState:
    return AgentState(
        question=question,
        chat_history=chat_history or [],
        current_step="start",
        relevant_tables=[],
        sql_query=None,
        sql_valid=False,
        sql_errors=[],
        query_results=None,
        query_success=False,
        anomalies=None,
        response="",
        error=None,
        retry_count=0,
        is_complete=False
    )


def update_state(state: AgentState, **updates) -> AgentState:
    new_state = dict(state)
    new_state.update(updates)
    return AgentState(**new_state)


def get_state_summary(state: AgentState) -> str:
    summary = f"""
    === Agent State Summary ===
    Question: {state['question']}
    Current Step: {state['current_step']}
    Tables Found: {len(state['relevant_tables'])}
    SQL Query: {'Yes' if state['sql_query'] else 'No'}
    SQL Valid: {state['sql_valid']}
    Query Success: {state['query_success']}
    Results: {len(state['query_results']) if state['query_results'] else 0} rows
    Anomalies: {len(state['anomalies']) if state['anomalies'] else 0}
    Error: {state['error'] or 'None'}
    Complete: {state['is_complete']}
    """
    return summary


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing Agent State...\n")
    
    # Create initial state
    state = create_initial_state(
        question="Which students have failing grades?",
        chat_history=[
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi! How can I help?"}
        ]
    )
    
    print("Initial State:")
    print(get_state_summary(state))
    
    # Update state
    state = update_state(state, 
        current_step="search_tables",
        relevant_tables=[{"table": "students"}, {"table": "grades"}]
    )
    
    print("\nAfter Update:")
    print(get_state_summary(state))
