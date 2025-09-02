#!/usr/bin/env python3
"""
Test Script for Voice-First CRM Prompt Engineering
Tests various voice command scenarios to validate prompt effectiveness
"""

import json
import requests
import time
from typing import Dict, List, Tuple

class PromptTester:
    def __init__(self, base_url: str = "http://localhost:11434", model_name: str = "deepseek-r1:1.5b"):
        """Initialize the prompt tester"""
        self.base_url = base_url
        self.model_name = model_name
        self.api_url = f"{self.base_url}/api/generate"
        
    def test_prompt(self, prompt: str, expected_action: str, expected_status: str = None, expected_note: str = None) -> Tuple[bool, str, Dict]:
        """Test a specific prompt and validate the response"""
        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 500
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=60)
            
            if response.status_code != 200:
                return False, f"API error: {response.status_code}", {}
            
            result = response.json()
            raw_response = result.get('response', '').strip()
            
            # Clean the response (same logic as ollama_client.py)
            cleaned_response = self.clean_response(raw_response)
            
            # Try to parse JSON
            try:
                parsed_action = json.loads(cleaned_response)
                return self.validate_response(parsed_action, expected_action, expected_status, expected_note), cleaned_response, parsed_action
            except json.JSONDecodeError as e:
                return False, f"JSON parse error: {e}", {}
                
        except Exception as e:
            return False, f"Request error: {e}", {}
    
    def clean_response(self, response: str) -> str:
        """Clean the response using the same logic as ollama_client.py"""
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
        
        return response.strip()
    
    def validate_response(self, parsed_action: Dict, expected_action: str, expected_status: str = None, expected_note: str = None) -> bool:
        """Validate that the parsed action matches expectations"""
        # Check required fields
        required_fields = ['action', 'lead']
        if not all(field in parsed_action for field in required_fields):
            return False
        
        # Check action type
        if parsed_action['action'] != expected_action:
            return False
        
        # Check status if expected
        if expected_status and parsed_action.get('status') != expected_status:
            return False
        
        # Check note if expected
        if expected_note and parsed_action.get('note') != expected_note:
            return False
        
        return True
    
    def run_test_suite(self) -> Dict:
        """Run the complete test suite"""
        print("🧪 Running Voice-First CRM Prompt Test Suite")
        print("=" * 60)
        
        # Test cases with expected results
        test_cases = [
            {
                "name": "Status Update Only",
                "command": "Update John Smith status to qualified",
                "expected_action": "update_status",
                "expected_status": "Qualified",
                "expected_note": None
            },
            {
                "name": "Note Addition Only",
                "command": "Add note to Sarah Johnson about budget approval",
                "expected_action": "add_note",
                "expected_status": None,
                "expected_note": "Budget approval"
            },
            {
                "name": "Status and Note Combined",
                "command": "Change Mike Chen to proposal and add note about technical review",
                "expected_action": "update_status_and_note",
                "expected_status": "Proposal",
                "expected_note": "Technical review"
            },
            {
                "name": "Simple Status Change",
                "command": "Set Lisa Rodriguez to negotiation",
                "expected_action": "update_status",
                "expected_status": "Negotiation",
                "expected_note": None
            },
            {
                "name": "Note with About",
                "command": "Add note about customer feedback to David Kim",
                "expected_action": "add_note",
                "expected_status": None,
                "expected_note": "Customer feedback"
            },
            {
                "name": "Complex Combined Action",
                "command": "Update Emma Wilson to closed won and mention deal closed for $50K",
                "expected_action": "update_status_and_note",
                "expected_status": "Closed Won",
                "expected_note": "Deal closed for $50K"
            }
        ]
        
        results = {
            "total_tests": len(test_cases),
            "passed": 0,
            "failed": 0,
            "test_results": []
        }
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📋 Test {i}/{len(test_cases)}: {test_case['name']}")
            print(f"Command: '{test_case['command']}'")
            print(f"Expected: {test_case['expected_action']}")
            
            # Create the prompt
            prompt = self.create_prompt(test_case['command'])
            
            # Test the prompt
            success, error_msg, parsed_action = self.test_prompt(
                prompt, 
                test_case['expected_action'],
                test_case['expected_status'],
                test_case['expected_note']
            )
            
            if success:
                print(f"✅ PASSED - Action: {parsed_action.get('action')}")
                results["passed"] += 1
            else:
                print(f"❌ FAILED - {error_msg}")
                if parsed_action:
                    print(f"   Got: {parsed_action}")
                results["failed"] += 1
            
            # Store result
            results["test_results"].append({
                "test_name": test_case['name'],
                "command": test_case['command'],
                "expected": test_case['expected_action'],
                "success": success,
                "error": error_msg if not success else None,
                "result": parsed_action if success else None
            })
            
            # Brief pause between tests
            time.sleep(1)
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 TEST SUMMARY")
        print(f"Total Tests: {results['total_tests']}")
        print(f"Passed: {results['passed']} ✅")
        print(f"Failed: {results['failed']} ❌")
        print(f"Success Rate: {(results['passed']/results['total_tests']*100):.1f}%")
        
        return results
    
    def create_prompt(self, command: str) -> str:
        """Create the prompt for testing (same as ollama_client.py)"""
        return f"""
You are a CRM assistant. Parse the following voice command and return a JSON response with the action to take.

Voice command: "{command}"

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

CRITICAL: Parse "{command}" and return ONLY the JSON. No thinking, no explanations.

JSON response:"""

def main():
    """Main function to run the test suite"""
    print("🚀 Voice-First CRM Prompt Testing Tool")
    print("Make sure Ollama is running with your model!")
    
    # Check if Ollama is running
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code != 200:
            print("❌ Ollama is not running. Please start Ollama first.")
            return
    except:
        print("❌ Cannot connect to Ollama. Please start Ollama first.")
        return
    
    # Get available models
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        models = response.json().get('models', [])
        available_models = [model['name'] for model in models]
        print(f"✅ Available models: {', '.join(available_models)}")
    except Exception as e:
        print(f"⚠️  Could not get model list: {e}")
        available_models = []
    
    # Create tester
    tester = PromptTester()
    
    # Run tests
    results = tester.run_test_suite()
    
    # Save results to file
    with open("prompt_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n💾 Results saved to: prompt_test_results.json")
    
    # Suggest improvements if tests failed
    if results["failed"] > 0:
        print("\n🔧 SUGGESTIONS FOR IMPROVEMENT:")
        print("1. Review failed test cases to identify patterns")
        print("2. Adjust prompt examples to cover edge cases")
        print("3. Consider adding more specific rules for ambiguous cases")
        print("4. Test with different temperature settings")

if __name__ == "__main__":
    main()
