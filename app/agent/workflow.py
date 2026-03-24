"""
Agent Workflow.
Builds the LangGraph state machine that controls agent flow.
"""

# ============================================
# IMPORTS
# ============================================
from langgraph.graph import StateGraph, END
from app.agent.state import AgentState, create_initial_state
from app.agent.nodes import smart_agent_node




# ============================================
# BUILD WORKFLOW
# ============================================
def build_workflow() -> StateGraph:
    """
    Build and return the agent workflow graph.
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("smart_agent", smart_agent_node)
    workflow.set_entry_point("smart_agent")
    workflow.add_edge("smart_agent", END)
    return workflow


_compiled_workflow = None

def get_workflow():
    global _compiled_workflow
    if _compiled_workflow is None:
        workflow = build_workflow()
        _compiled_workflow = workflow.compile()
    return _compiled_workflow


def run_agent(question: str, chat_history: list = None) -> dict:
    initial_state = create_initial_state(question, chat_history)
    workflow = get_workflow()

    try:
        final_state = workflow.invoke(initial_state)

        return {
            "success": True,
            "response": final_state.get('response', 'No  response generated'),
            "sql_query": final_state.get('sql_query'),
            "query_results": final_state.get('query_results'),
            "anomalies": final_state.get('anomalies'),
            "error": final_state.get('error')
        }
    except Exception as e:
        return {
            "success": False,
            "response": f"An error occured: {str(e)}",
            "error": str(e)
        }

if __name__ == "__main__":
    print("Testing Smart Agent Workflow...\n")
    
    # Test 1: General chat
    print("=" * 50)
    print("Test 1: General Chat")
    print("=" * 50)
    result = run_agent("Hi, how are you?")
    print(f"Response: {result['response'][:200]}...")
    
    # Test 2: Database query
    print("\n" + "=" * 50)
    print("Test 2: Database Query")
    print("=" * 50)
    result = run_agent("How many students are there?")
    print(f"Response: {result['response'][:200]}...")
    if result.get('sql_query'):
        print(f"SQL: {result['sql_query']}")
    
    print("\nWorkflow test complete!")
