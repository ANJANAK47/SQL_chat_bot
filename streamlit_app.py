"""
Smart SQL Chatbot - Simple Chat Interface
"""

# ============================================
# IMPORTS
# ============================================
import streamlit as st
from app.agent.workflow import run_agent
from app.memory.chat_memory import get_chat_memory, reset_chat_memory


# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="Smart SQL Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ============================================
# CUSTOM CSS
# ============================================
st.markdown("""
<style>
    .main-title {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 10px;
    }
    .subtitle {
        text-align: center;
        color: #888;
        margin-bottom: 20px;
    }
    .stButton > button {
        border-radius: 20px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================
# INITIALIZE SESSION STATE
# ============================================
if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_memory" not in st.session_state:
    st.session_state.chat_memory = get_chat_memory()


# ============================================
# SIDEBAR
# ============================================
with st.sidebar:
    st.markdown("### 🤖 Smart SQL Chatbot")
    st.markdown("---")
    
    st.markdown("#### 💡 Quick Examples:")
    examples = [
        "How many students?",
        "Show Computer Science students",
        "Find failing students",
        "List all courses",
        "Who is Derek Rivera?"
    ]
    for q in examples:
        if st.button(q, key=f"ex_{q}", use_container_width=True):
            st.session_state.pending_question = q
    
    st.markdown("---")
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat_memory = reset_chat_memory()
        st.rerun()
    
    st.markdown("---")
    st.markdown(f"💬 Messages: {len(st.session_state.messages)}")


# ============================================
# MAIN HEADER
# ============================================
st.markdown('<h1 class="main-title">🤖 Smart SQL Chatbot</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Chat naturally or ask about student data</p>', unsafe_allow_html=True)


# ============================================
# DISPLAY CHAT HISTORY
# ============================================
chat_container = st.container()

with chat_container:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            if message.get("sql_query"):
                with st.expander("🔍 View SQL Query"):
                    st.code(message["sql_query"], language="sql")
            
            if message.get("anomalies"):
                with st.expander(f"⚠️ Anomalies ({len(message['anomalies'])})"):
                    for a in message["anomalies"][:5]:
                        st.markdown(f"- **{a.get('name', 'Unknown')}**")


# ============================================
# CHAT INPUT
# ============================================
st.markdown("---")

# Check for pending question from sidebar buttons
if "pending_question" in st.session_state:
    prompt = st.session_state.pending_question
    del st.session_state.pending_question
else:
    prompt = st.chat_input("Type your message here...")

# Process the prompt
if prompt:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.chat_memory.add_message("user", prompt)
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("🤔 Thinking..."):
            chat_history = st.session_state.chat_memory.get_history()
            result = run_agent(prompt, chat_history)
            
            response = result.get("response", "I couldn't generate a response.")
            sql_query = result.get("sql_query")
            anomalies = result.get("anomalies")
            
            st.markdown(response)
            
            if sql_query:
                with st.expander("🔍 View SQL Query"):
                    st.code(sql_query, language="sql")
            
            if anomalies:
                with st.expander(f"⚠️ Anomalies ({len(anomalies)})"):
                    for a in anomalies[:5]:
                        st.markdown(f"- **{a.get('name', 'Unknown')}**")
            
            st.session_state.messages.append({
                "role": "assistant",
                "content": response,
                "sql_query": sql_query,
                "anomalies": anomalies
            })
            
            st.session_state.chat_memory.add_message(
                "assistant",
                response,
                metadata={"sql_query": sql_query, "anomalies": anomalies}
            )


# ============================================
# FOOTER
# ============================================
st.markdown(
    '<p style="text-align: center; color: #666; font-size: 0.8rem; margin-top: 20px;">'
    '🎓 Smart SQL Chatbot | Chat + Database Queries + Anomaly Detection'
    '</p>',
    unsafe_allow_html=True
)
