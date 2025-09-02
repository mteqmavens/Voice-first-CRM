#!/usr/bin/env python3
"""
Ollama client for communicating with DeepSeek-R1 model
Handles API calls and JSON response parsing
"""

import requests
import json
import streamlit as st
import time
from typing import Dict, Optional, Tuple

class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 120, model_name: str = "deepseek-r1:1.5b"):
        """Initialize Ollama client"""
        self.base_url = base_url
        self.model_name = model_name
        self.api_url = f"{self.base_url}/api/generate"
        self.timeout = timeout
    
    def is_ollama_running(self) -> bool:
        """Check if Ollama service is running"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def get_available_models(self) -> list:
        """Get list of available models from Ollama"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return [model['name'] for model in models]
            return []
        except Exception as e:
            st.error(f"Error getting models: {e}")
            return []
    
    def check_model_performance(self) -> Tuple[bool, str]:
        """Check if the model is responding within reasonable time"""
        try:
            # Simple test prompt to check response time
            test_prompt = "Hello, how are you?"
            start_time = time.time()
            
            payload = {
                "model": self.model_name,
                "prompt": test_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 50  # Short response for testing
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=30)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                if response_time < 10:
                    return True, f"Model responding quickly ({response_time:.1f}s)"
                elif response_time < 30:
                    return True, f"Model responding slowly ({response_time:.1f}s) - consider increasing timeout"
                else:
                    return False, f"Model very slow ({response_time:.1f}s) - timeout likely"
            else:
                return False, f"Model test failed: {response.status_code}"
                
        except requests.exceptions.Timeout:
            return False, "Model test timed out - model may be overloaded"
        except Exception as e:
            return False, f"Model test error: {e}"
    
    def generate_response(self, prompt: str, max_retries: int = 2) -> Tuple[Optional[str], Optional[str]]:
        """Generate response from DeepSeek-R1 model via Ollama with retry mechanism"""
        
        # Check if Ollama is running
        if not self.is_ollama_running():
            return None, "Ollama service is not running. Please start Ollama and ensure DeepSeek-R1 model is available."
        
        # Check if model is available
        available_models = self.get_available_models()
        if not any(self.model_name in model for model in available_models):
            return None, f"Model {self.model_name} not found. Available models: {', '.join(available_models)}"
        
        for attempt in range(max_retries + 1):
            try:
                payload = {
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.1,  # Low temperature for consistent JSON output
                        "top_p": 0.9,
                        "num_predict": 500
                    }
                }
                
                response = requests.post(self.api_url, json=payload, timeout=self.timeout)
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('response', '').strip(), None
                else:
                    return None, f"API error: {response.status_code} - {response.text}"
                    
            except requests.exceptions.Timeout:
                if attempt < max_retries:
                    # Reduce timeout for retry attempts
                    retry_timeout = max(30, self.timeout // 2)
                    st.warning(f"Attempt {attempt + 1} timed out. Retrying with {retry_timeout}s timeout...")
                    time.sleep(1)  # Brief pause before retry
                    continue
                else:
                    return None, f"Request timeout after {max_retries + 1} attempts. The model might be taking too long to respond. Try increasing the timeout or using a smaller model."
            except requests.exceptions.RequestException as e:
                return None, f"Request error: {e}"
            except Exception as e:
                return None, f"Unexpected error: {e}"
        
        return None, "Max retries exceeded"
    
    def parse_crm_action(self, transcript: str) -> Tuple[Optional[Dict], Optional[str]]:
        """Parse transcript and get structured CRM action from DeepSeek-R1"""
        
        # Craft the prompt for structured JSON output
        prompt = f"""
You are a CRM assistant. Parse the following voice command and return a JSON response with the action to take.

Voice command: "{transcript}"

Available actions:
- update_status: Change the status of a lead (ONLY when status is mentioned, NO note)
- add_note: Add a note to a lead (ONLY when note is mentioned, NO status change)
- update_status_and_note: Do both actions (ONLY when BOTH status AND note are explicitly mentioned)

Return ONLY valid JSON in this exact format:
{{
    "action": "update_status" | "add_note" | "update_status_and_note",
    "lead": "Lead Name",
    "status": "New" | "Qualified" | "Proposal" | "Negotiation" | "Closed Won" | "Closed Lost" | null,
    "note": "Note text" | null
}}

CRITICAL RULES:
1. Extract the lead name from the transcript
2. For status changes: Look for words like "status to", "change to", "update to", "set to" + status name
3. For notes: Look for words like "note about", "add note", "mention", "about" + note content
4. Action selection:
   - "update_status": ONLY when status is mentioned (note = null)
   - "add_note": ONLY when note is mentioned (status = null)  
   - "update_status_and_note": ONLY when BOTH status AND note are explicitly mentioned
5. IMPORTANT: "to [status]" means ONLY status change, NOT a note!

Examples:
- "Update John Smith status to qualified" → {{"action": "update_status", "lead": "John Smith", "status": "Qualified", "note": null}}
- "Add note to Sarah Johnson about budget approval" → {{"action": "add_note", "lead": "Sarah Johnson", "status": null, "note": "Budget approval"}}
- "Change Mike Chen to proposal and add note about technical review" → {{"action": "update_status_and_note", "lead": "Mike Chen", "status": "Proposal", "note": "Technical review"}}

CRITICAL: Parse "{transcript}" and return ONLY the JSON. No thinking, no explanations.

JSON response:"""

        # Try to get response from model with retry mechanism
        max_attempts = 2
        for attempt in range(max_attempts):
            if attempt == 0:
                # First attempt with original prompt
                response, error = self.generate_response(prompt)
            else:
                                # Second attempt with simplified prompt
                simple_prompt = f"""
Parse this voice command: "{transcript}"

CRITICAL: "to [status]" means ONLY status change, NOT a note!

Return ONLY a JSON object with these fields:
- action: "update_status" (status only), "add_note" (note only), or "update_status_and_note" (BOTH)
- lead: the person's name
- status: "New", "Qualified", "Proposal", "Negotiation", "Closed Won", "Closed Lost", or null
- note: the note text or null

Examples:
- "Update John Smith status to qualified" → {{"action": "update_status", "lead": "John Smith", "status": "Qualified", "note": null}}
- "Add note about budget approval" → {{"action": "add_note", "lead": "John Smith", "status": null, "note": "Budget approval"}}

JSON:"""
                response, error = self.generate_response(simple_prompt)
            
            if error:
                if attempt == max_attempts - 1:  # Last attempt
                    return None, error
                continue
            
            # Debug: log the raw response for troubleshooting
            st.write(f"Debug - Attempt {attempt + 1} raw response: {repr(response)}")
            
            # Try to parse JSON response
            try:
                # Clean the response - remove any markdown formatting and thinking tags
                response = response.strip()
                
                # Remove <think> tags and their content
                if '<think>' in response and '</think>' in response:
                    start_tag = response.find('<think>')
                    end_tag = response.find('</think>')
                    if start_tag != -1 and end_tag != -1:
                        response = response[:start_tag] + response[end_tag + 8:]
                
                # Remove markdown code blocks
                if response.startswith('```json'):
                    response = response[7:]
                if response.endswith('```'):
                    response = response[:-3]
                
                # Remove any remaining thinking tags or explanations
                response = response.strip()
                
                # More sophisticated JSON extraction for nested braces
                def find_complete_json(text):
                    """Find the first complete JSON object in the text"""
                    start = text.find('{')
                    if start == -1:
                        return None
                    
                    brace_count = 0
                    for i, char in enumerate(text[start:], start):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                return text[start:i+1]
                    return None
                
                # Try to find complete JSON
                json_content = find_complete_json(response)
                if json_content:
                    response = json_content
                else:
                    # Fallback to simple brace extraction
                    start_brace = response.find('{')
                    end_brace = response.rfind('}')
                    if start_brace != -1 and end_brace != -1 and start_brace < end_brace:
                        response = response[start_brace:end_brace + 1]
                
                response = response.strip()
                
                # Debug: log the cleaned response
                st.write(f"Debug - Attempt {attempt + 1} cleaned response: {repr(response)}")
                
                parsed_action = json.loads(response)
                
                # Validate the parsed action
                required_fields = ['action', 'lead']
                if not all(field in parsed_action for field in required_fields):
                    if attempt < max_attempts - 1:  # Try again if not last attempt
                        continue
                    return None, f"Missing required fields: {required_fields}"
                
                if parsed_action['action'] not in ['update_status', 'add_note', 'update_status_and_note']:
                    if attempt < max_attempts - 1:  # Try again if not last attempt
                        continue
                    return None, f"Invalid action: {parsed_action['action']}"
                
                # Check for template/placeholder responses
                if any(isinstance(value, str) and ('string' in value.lower() or 'name' in value.lower() or 'applicable' in value.lower()) for value in parsed_action.values()):
                    if attempt < max_attempts - 1:  # Try again if not last attempt
                        continue
                    return None, f"Model returned template instead of parsed data. Raw response: {response}"
                
                return parsed_action, None
                
            except json.JSONDecodeError as e:
                if attempt < max_attempts - 1:  # Try again if not last attempt
                    st.warning(f"Attempt {attempt + 1} failed to parse JSON, trying again...")
                    continue
                return None, f"Failed to parse JSON response: {e}. Raw response: {response}"
            except Exception as e:
                if attempt < max_attempts - 1:  # Try again if not last attempt
                    st.warning(f"Attempt {attempt + 1} failed with error: {e}, trying again...")
                    continue
                return None, f"Error parsing response: {e}"
        
        return None, "All parsing attempts failed"

    def set_model(self, model_name: str):
        """Change the model being used"""
        self.model_name = model_name
        self.api_url = f"{self.base_url}/api/generate"

# For testing without Ollama
def get_test_action():
    """Return a test CRM action for development/testing"""
    test_actions = [
        {
            "action": "update_status",
            "lead": "John Smith",
            "status": "Qualified",
            "note": None
        },
        {
            "action": "add_note",
            "lead": "Sarah Johnson",
            "status": None,
            "note": "Budget approved, technical review scheduled"
        },
        {
            "action": "update_status_and_note",
            "lead": "Mike Chen",
            "status": "Proposal",
            "note": "Follow-up call scheduled for next week"
        }
    ]
    import random
    return random.choice(test_actions)
