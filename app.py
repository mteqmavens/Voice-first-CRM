#!/usr/bin/env python3
"""
Voice-first CRM Application
Main Streamlit app that integrates browser-based audio recording, Ollama LLM, and database operations
"""

import streamlit as st
import json
import time
from datetime import datetime
import pandas as pd

# Import our custom modules
from speech_recognition import record_voice_with_browser, get_test_transcript
from ollama_client import OllamaClient, get_test_action
from database import CRMDatabase

# Page configuration
st.set_page_config(
    page_title="Voice-First CRM",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .error-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
    .info-box {
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
    .mic-button {
        background-color: #dc3545;
        color: white;
        border: none;
        padding: 1rem 2rem;
        border-radius: 50px;
        font-size: 1.2rem;
        cursor: pointer;
        transition: all 0.3s;
    }
    .mic-button:hover {
        background-color: #c82333;
        transform: scale(1.05);
    }
    .lead-card {
        border: 1px solid #ddd;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'transcript' not in st.session_state:
        st.session_state.transcript = ""
    if 'parsed_action' not in st.session_state:
        st.session_state.parsed_action = None
    if 'text_input_action' not in st.session_state:
        st.session_state.text_input_action = None
    if 'action_result' not in st.session_state:
        st.session_state.action_result = None
    if 'logs' not in st.session_state:
        st.session_state.logs = []
    if 'audio_file' not in st.session_state:
        st.session_state.audio_file = None

def add_log(message: str, log_type: str = "info"):
    """Add a log entry to the session state"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_entry = {
        "timestamp": timestamp,
        "message": message,
        "type": log_type
    }
    st.session_state.logs.insert(0, log_entry)
    # Keep only last 50 logs
    if len(st.session_state.logs) > 50:
        st.session_state.logs = st.session_state.logs[:50]

def display_logs():
    """Display the log entries"""
    if not st.session_state.logs:
        return
    
    st.subheader("📋 Activity Logs")
    
    for log in st.session_state.logs:
        if log["type"] == "success":
            st.markdown(f"✅ **{log['timestamp']}**: {log['message']}")
        elif log["type"] == "error":
            st.markdown(f"❌ **{log['timestamp']}**: {log['message']}")
        else:
            st.markdown(f"ℹ️ **{log['timestamp']}**: {log['message']}")

@st.cache_data(ttl=0)  # No caching - always fetch fresh data
def get_leads_data():
    """Get fresh leads data from database"""
    db = CRMDatabase()
    return db.get_all_leads()

@st.cache_data(ttl=0)  # No caching - always fetch fresh data
def get_status_counts():
    """Get fresh status counts from database"""
    db = CRMDatabase()
    return db.get_lead_count_by_status()

def display_leads_table():
    """Display leads in a table format"""
    # Force refresh of cached data
    st.cache_data.clear()
    
    leads = get_leads_data()
    
    if not leads:
        st.info("No leads found in the database.")
        return
    
    # Convert to DataFrame for better display
    df = pd.DataFrame(leads)
    df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
    df['updated_at'] = pd.to_datetime(df['updated_at']).dt.strftime('%Y-%m-%d %H:%M')
    
    st.subheader("📊 All Leads")
    st.dataframe(df, width='stretch')

def display_status_dashboard():
    """Display CRM status dashboard"""
    # Force refresh of cached data
    st.cache_data.clear()
    
    status_counts = get_status_counts()
    
    if not status_counts:
        return
    
    st.subheader("📈 Lead Status Dashboard")
    
    # Create columns for status cards
    cols = st.columns(len(status_counts))
    
    for i, (status, count) in enumerate(status_counts.items()):
        with cols[i]:
            st.metric(
                label=status,
                value=count,
                delta=None
            )

def process_voice_command(timeout_seconds: int = 180, selected_model: str = "deepseek-r1:1.5b"):
    """Main function to process voice commands"""
    
    # Initialize components
    db = CRMDatabase()
    ollama_client = OllamaClient(timeout=timeout_seconds, model_name=selected_model)
    
    # Check if database exists
    try:
        leads = db.get_all_leads()
        if not leads:
            st.error("Database not found or empty. Please run 'python init_db.py' first.")
            return
    except Exception as e:
        st.error(f"Database error: {e}")
        return
    
    # Check Ollama status
    if not ollama_client.is_ollama_running():
        st.warning("⚠️ Ollama service is not running. Please start Ollama and ensure the DeepSeek-R1 model is available.")
        st.info("For testing, you can use the text input field below.")
    else:
        # Check model performance
        is_performing, perf_message = ollama_client.check_model_performance()
        if is_performing:
            st.success(f"✅ {perf_message}")
        else:
            st.warning(f"⚠️ {perf_message}")
            st.info("Consider using a smaller model or increasing timeout if issues persist.")
    
    # Voice recording section
    st.subheader("Voice Command")
    
    # Browser-based voice recording
    audio_file_path, transcript = record_voice_with_browser()
    
    if audio_file_path:
        st.session_state.audio_file = audio_file_path
        
        if transcript:
            # Transcript was provided during recording
            st.session_state.transcript = transcript
            add_log(f"Audio recorded and transcribed: {transcript}", "success")
            st.success("✅ Audio recorded and transcribed successfully!")
        else:
            # Still waiting for transcription
            add_log("Audio recorded, waiting for transcription", "info")
            st.info("🎯 Please complete the transcription above to continue")
    
    # Display transcript
    if st.session_state.transcript:
        st.subheader("📝 Transcribed Text")
        st.info(st.session_state.transcript)
        
        # Process with Ollama for action parsing
        if st.button("🤖 Parse Action with AI", key="parse_button"):
            with st.spinner("🤖 Parsing action with DeepSeek-R1..."):
                try:
                    # Get real response from Ollama
                    add_log(f"Processing voice command: {st.session_state.transcript}", "info")
                    parsed_action, error = ollama_client.parse_crm_action(st.session_state.transcript)
                    
                    if error:
                        st.warning(f"Ollama error: {error}")
                        add_log(f"Ollama processing failed: {error}", "error")
                        # Fallback to test action
                        parsed_action = get_test_action()
                        st.info("Using test action for demonstration")
                        add_log("Using test action for demonstration", "info")
                    
                    st.session_state.parsed_action = parsed_action
                    add_log(f"Voice command parsed successfully: {json.dumps(parsed_action, indent=2)}", "success")
                    
                    # Auto-execute the action after successful parsing
                    st.success("🤖 Action parsed successfully! Executing automatically...")
                    add_log("Auto-executing parsed action...", "info")
                    
                    # Execute the action automatically
                    action = parsed_action
                    lead_name = action.get("lead")
                    action_type = action.get("action")
                    status = action.get("status")
                    note = action.get("note")
                    
                    success = False
                    message = ""
                    
                    try:
                        if action_type == "update_status" and status:
                            success, message = db.update_lead_status(lead_name, status)
                        elif action_type == "add_note" and note:
                            success, message = db.add_lead_note(lead_name, note)
                        elif action_type == "update_status_and_note" and status and note:
                            success, message = db.update_lead_status_and_note(lead_name, status, note)
                        else:
                            message = "Invalid action parameters"
                            success = False
                        
                        if success:
                            st.session_state.action_result = {"success": True, "message": message}
                            add_log(f"Action auto-executed successfully: {message}", "success")
                            st.success(f"✅ {message}")
                        else:
                            st.session_state.action_result = {"success": False, "message": message}
                            add_log(f"Action auto-execution failed: {message}", "error")
                            st.error(f"❌ {message}")
                            
                    except Exception as e:
                        error_msg = f"Database operation failed: {e}"
                        st.session_state.action_result = {"success": False, "message": error_msg}
                        add_log(error_msg, "error")
                        st.error(f"❌ {error_msg}")
                    
                except Exception as e:
                    st.error(f"AI processing failed: {e}")
                    add_log(f"AI processing failed: {e}", "error")
                    # Fallback to test action
                    parsed_action = get_test_action()
                    st.session_state.parsed_action = parsed_action
                    st.info("Using test action for demonstration")
                    add_log("Using test action for demonstration", "info")
    
    # Display parsed action from voice command
    if st.session_state.parsed_action:
        st.subheader("🤖 Parsed Action (Voice Command)")
        st.json(st.session_state.parsed_action)
        
        # Execute the action
        if st.button("✅ Execute Action", key="execute_button"):
            action = st.session_state.parsed_action
            lead_name = action.get("lead")
            action_type = action.get("action")
            status = action.get("status")
            note = action.get("note")
            
            success = False
            message = ""
            
            try:
                if action_type == "update_status" and status:
                    success, message = db.update_lead_status(lead_name, status)
                elif action_type == "add_note" and note:
                    success, message = db.add_lead_note(lead_name, note)
                elif action_type == "update_status_and_note" and status and note:
                    success, message = db.update_lead_status_and_note(lead_name, status, note)
                else:
                    message = "Invalid action parameters"
                    success = False
                
                if success:
                    st.session_state.action_result = {"success": True, "message": message}
                    add_log(f"Action executed successfully: {message}", "success")
                    st.success(message)
                else:
                    st.session_state.action_result = {"success": False, "message": message}
                    add_log(f"Action failed: {message}", "error")
                    st.error(message)
                    
            except Exception as e:
                error_msg = f"Database operation failed: {e}"
                st.session_state.action_result = {"success": False, "message": error_msg}
                add_log(error_msg, "error")
                st.error(error_msg)
    
    # Text input fallback for testing
    st.subheader("📝 Text Input (Testing)")
    test_input = st.text_area("Enter voice command text for testing:", 
                              placeholder="e.g., Update John Smith status to qualified and add note about budget approval")
    
    if st.button("🤖 Process Text Input"):
        if test_input.strip():
            st.session_state.transcript = test_input.strip()
            add_log(f"Text input: {test_input.strip()}", "info")
            
            with st.spinner("🤖 Processing with DeepSeek-R1..."):
                try:
                    parsed_action, error = ollama_client.parse_crm_action(test_input.strip())
                    
                    if error:
                        st.warning(f"Ollama error: {error}")
                        add_log(f"Ollama processing failed: {error}", "error")
                        parsed_action = get_test_action()
                        st.info("Using test action for demonstration")
                        add_log("Using test action for demonstration", "info")
                    
                    st.session_state.text_input_action = parsed_action
                    add_log(f"Text input parsed successfully: {json.dumps(parsed_action, indent=2)}", "success")
                    
                    # Auto-execute the text input action after successful parsing
                    st.success("🤖 Text input action parsed successfully! Executing automatically...")
                    add_log("Auto-executing text input action...", "info")
                    
                    # Execute the action automatically
                    action = parsed_action
                    lead_name = action.get("lead")
                    action_type = action.get("action")
                    status = action.get("status")
                    note = action.get("note")
                    
                    success = False
                    message = ""
                    
                    try:
                        # Initialize database connection for text input execution
                        db = CRMDatabase()
                        
                        if action_type == "update_status" and status:
                            success, message = db.update_lead_status(lead_name, status)
                        elif action_type == "add_note" and note:
                            success, message = db.add_lead_note(lead_name, note)
                        elif action_type == "update_status_and_note" and status and note:
                            success, message = db.update_lead_status_and_note(lead_name, status, note)
                        else:
                            message = "Invalid action parameters"
                            success = False
                        
                        if success:
                            st.session_state.action_result = {"success": True, "message": message}
                            add_log(f"Text input action auto-executed successfully: {message}", "success")
                            st.success(f"✅ {message}")
                        else:
                            st.session_state.action_result = {"success": False, "message": message}
                            add_log(f"Text input action auto-execution failed: {message}", "error")
                            st.error(f"❌ {message}")
                            
                    except Exception as e:
                        error_msg = f"Database operation failed: {e}"
                        st.session_state.action_result = {"success": False, "message": error_msg}
                        add_log(error_msg, "error")
                        st.error(f"❌ {error_msg}")
                    
                except Exception as e:
                    st.error(f"AI processing failed: {e}")
                    add_log(f"AI processing failed: {e}", "error")
                    parsed_action = get_test_action()
                    st.session_state.text_input_action = parsed_action
                    st.info("Using test action for demonstration")
                    add_log("Using test action for demonstration", "info")
        else:
            st.warning("Please enter some text to process.")
    
    # Display parsed action from text input
    if st.session_state.text_input_action:
        st.subheader("🤖 Parsed Action (Text Input)")
        st.json(st.session_state.text_input_action)
        
        # Show execution result if available
        if st.session_state.get('action_result'):
            if st.session_state.action_result.get('success'):
                st.success(f"✅ {st.session_state.action_result.get('message', 'Action completed successfully')}")
            else:
                st.error(f"❌ {st.session_state.action_result.get('message', 'Action failed')}")

def main():
    """Main application function"""
    
    # Initialize session state
    initialize_session_state()
    
    # Header
    st.markdown('<h1 class="main-header">Voice-First CRM</h1>', unsafe_allow_html=True)
    st.markdown("**Update your CRM records using just your voice!**")
    
    # Sidebar
    st.sidebar.title("🎯 Quick Actions")
    
    # Timeout configuration
    st.sidebar.subheader("⚙️ Ollama Settings")
    timeout_seconds = st.sidebar.slider(
        "Request Timeout (seconds)", 
        min_value=30, 
        max_value=300, 
        value=180, 
        step=30,
        help="Increase timeout if you experience timeouts with larger models"
    )
    
    # Model selection
    available_models = ["deepseek-r1:1.5b", "deepseek-coder:6.7b", "llama3.1:8b", "mistral:7b"]
    selected_model = st.sidebar.selectbox(
        "Model",
        options=available_models,
        index=0,
        help="Select a model. Smaller models are faster but may be less accurate."
    )
    
    if st.sidebar.button("🔄 Refresh Data"):
        # Clear all cached data to force fresh database queries
        st.cache_data.clear()
        st.success("🔄 Data refreshed! Fetching latest data from database...")
        st.rerun()
    
    if st.sidebar.button("🗑️ Clear Logs"):
        st.session_state.logs = []
        st.success("🗑️ Logs cleared!")
        st.rerun()
    
    # Main content
    tab1, tab2, tab3 = st.tabs(["🎤 Voice Commands", "📊 CRM Dashboard", "📋 Activity Logs"])
    
    with tab1:
        process_voice_command(timeout_seconds, selected_model)
    
    with tab2:
        display_status_dashboard()
        display_leads_table()
    
    with tab3:
        display_logs()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>Voice-First CRM | Powered by Browser Audio + DeepSeek-R1 + Streamlit</p>
        <p>Make sure Ollama is running with: <code>ollama run deepseek-r1:1.5b</code></p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
