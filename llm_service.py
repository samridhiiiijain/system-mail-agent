"""
Gemini LLM service for analyzing email content and classifying actions
"""
import google.generativeai as genai
import config
import json


class LLMService:
    """Service for interacting with Gemini LLM API"""
    
    def __init__(self):
        if not config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=config.GEMINI_API_KEY)
        # Try to use the configured model, with fallback
        try:
            self.model = genai.GenerativeModel(config.GEMINI_MODEL)
        except Exception as e:
            # Fallback to a known working model
            print(f"Warning: Could not load model '{config.GEMINI_MODEL}', trying fallback...")
            try:
                self.model = genai.GenerativeModel('gemini-pro-latest')
            except:
                self.model = genai.GenerativeModel('gemini-pro')
    
    def analyze_email(self, email_subject, email_body, email_from):
        """
        Analyze email content and classify action type
        
        Args:
            email_subject: Email subject line
            email_body: Email body text
            email_from: Sender email address
        
        Returns:
            dict with 'action_type', 'alert_type', 'issue_summary', 'analysis'
        """
        prompt = self._create_analysis_prompt(email_subject, email_body, email_from)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': config.LLM_TEMPERATURE,
                }
            )
            
            # Parse LLM response
            analysis = self._parse_llm_response(response.text)
            return analysis
        
        except Exception as e:
            print(f"Error analyzing email with LLM: {e}")
            # Fallback to default analysis
            return {
                'action_type': 'backend',
                'alert_type': 'Unknown',
                'issue_summary': 'Failed to analyze email content',
                'analysis': str(e)
            }
    
    def _create_analysis_prompt(self, subject, body, sender):
        """Create prompt for LLM analysis"""
        prompt = f"""You are an expert system administrator analyzing an incoming alert email. 
Your task is to analyze the email content and classify it into one of three action types.

EMAIL DETAILS:
Subject: {subject}
From: {sender}
Body:
{body}

ACTION CLASSIFICATION:
You must classify this email into exactly ONE of the following action types:

1. "re-hit" - If the email indicates that a process needs to be re-run, re-executed, or re-triggered. 
   Examples: "Process failed, please retry", "Job needs to be rerun", "Task needs re-execution"

2. "backend" - If the email indicates a backend issue that needs fixing, such as:
   - Database connection issues
   - API failures
   - Server errors
   - Configuration problems
   - Infrastructure issues
   Examples: "Database connection failed", "API endpoint returning 500", "Server is down"

3. "code" - If the email indicates that code changes are required, such as:
   - Bug fixes needed
   - Feature implementation required
   - Code refactoring needed
   - Logic errors in code
   Examples: "Bug in payment processing", "Feature needs implementation", "Code error detected"

RESPONSE FORMAT:
Provide your response in the following JSON format:
{{
    "action_type": "re-hit" | "backend" | "code",
    "alert_type": "Brief alert category (e.g., 'Process Failure', 'Database Error', 'Code Bug')",
    "issue_summary": "A concise 2-3 sentence summary of the issue analyzed by you",
    "reasoning": "Brief explanation of why this action type was chosen"
}}

Analyze the email and respond with ONLY the JSON object, no additional text."""
        
        return prompt
    
    def _parse_llm_response(self, response_text):
        """Parse LLM response and extract structured data"""
        try:
            # Try to extract JSON from response
            response_text = response_text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                lines = response_text.split('\n')
                response_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else response_text
            
            # Parse JSON
            data = json.loads(response_text)
            
            # Validate action type
            action_type = data.get('action_type', '').lower()
            if action_type not in ['re-hit', 'backend', 'code']:
                # Try to infer from text
                if 're-hit' in action_type or 'retry' in action_type or 'rerun' in action_type:
                    action_type = 're-hit'
                elif 'code' in action_type or 'bug' in action_type or 'fix' in action_type:
                    action_type = 'code'
                else:
                    action_type = 'backend'
            
            return {
                'action_type': action_type,
                'alert_type': data.get('alert_type', 'Unknown Alert'),
                'issue_summary': data.get('issue_summary', 'No summary provided'),
                'analysis': data.get('reasoning', 'No reasoning provided')
            }
        
        except json.JSONDecodeError:
            # Fallback parsing if JSON parsing fails
            response_lower = response_text.lower()
            
            # Try to extract action type from text
            if 're-hit' in response_lower or 'retry' in response_lower or 'rerun' in response_lower:
                action_type = 're-hit'
            elif 'code' in response_lower or 'bug' in response_lower:
                action_type = 'code'
            else:
                action_type = 'backend'
            
            return {
                'action_type': action_type,
                'alert_type': 'Auto-detected Alert',
                'issue_summary': response_text[:200] if len(response_text) > 200 else response_text,
                'analysis': response_text
            }

