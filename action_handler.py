"""
Action handler for processing classified actions
"""
import config
from email_template import EmailTemplate
from gmail_service import GmailService
from rehit_service import RehitService


class ActionHandler:
    """Handles different action types and sends appropriate emails"""
    
    def __init__(self, gmail_service: GmailService):
        self.gmail_service = gmail_service
        self.email_template = EmailTemplate()
        self.rehit_service = RehitService()
    
    def handle_rehit_action(self, analysis, original_email):
        """
        Handle re-hit action - system performs auto re-hit on the server from which email came
        
        Args:
            analysis: LLM analysis dict with 'alert_type', 'issue_summary'
            original_email: Original email content dict with 'server' field
        
        Returns:
            True if re-hit triggered and email sent successfully
        """
        print(f"Processing re-hit action for alert: {analysis['alert_type']}")
        
        server_domain = original_email.get('server', '').lower()
        
        if not server_domain:
            print("Warning: No server domain found in email. Cannot trigger re-hit.")
            rehit_success = False
            rehit_message = "No server domain found in email"
        else:
            # Trigger re-hit on the server from which email came
            print(f"Triggering re-hit on server: {server_domain}")
            rehit_success, rehit_message = self.rehit_service.trigger_rehit(
                server_domain,
                original_email
            )
            
            if rehit_success:
                print(f"✓ Re-hit triggered successfully: {rehit_message}")
            else:
                print(f"✗ Re-hit failed: {rehit_message}")
        
        # Send notification email to team lead with re-hit status
        subject, body = self.email_template.generate_rehit_email(
            analysis['alert_type'],
            analysis['issue_summary'],
            original_email,
            rehit_success,
            rehit_message
        )
        
        recipient = config.TEAM_LEADS['re-hit']
        print(f"Sending notification email to: {recipient}")
        email_sent = self.gmail_service.send_email(recipient, subject, body)
        
        return rehit_success and email_sent
    
    def handle_backend_action(self, analysis, original_email):
        """
        Handle backend action - send email to backend team
        
        Args:
            analysis: LLM analysis dict with 'alert_type', 'issue_summary'
            original_email: Original email content dict
        
        Returns:
            True if email sent successfully
        """
        print(f"Processing backend action for alert: {analysis['alert_type']}")
        
        subject, body = self.email_template.generate_backend_email(
            analysis['alert_type'],
            analysis['issue_summary'],
            original_email
        )
        
        recipient = config.TEAM_LEADS['backend']
        print(f"Sending notification email to: {recipient}")
        return self.gmail_service.send_email(recipient, subject, body)
    
    def handle_code_action(self, analysis, original_email):
        """
        Handle code action - send email to code team
        
        Args:
            analysis: LLM analysis dict with 'alert_type', 'issue_summary'
            original_email: Original email content dict
        
        Returns:
            True if email sent successfully
        """
        print(f"Processing code action for alert: {analysis['alert_type']}")
        
        subject, body = self.email_template.generate_code_email(
            analysis['alert_type'],
            analysis['issue_summary'],
            original_email
        )
        
        recipient = config.TEAM_LEADS['code']
        print(f"Sending notification email to: {recipient}")
        return self.gmail_service.send_email(recipient, subject, body)
    
    def process_action(self, action_type, analysis, original_email):
        """
        Process action based on classification
        
        Args:
            action_type: One of 're-hit', 'backend', 'code'
            analysis: LLM analysis dict
            original_email: Original email content dict
        
        Returns:
            True if processed successfully
        """
        handlers = {
            're-hit': self.handle_rehit_action,
            'backend': self.handle_backend_action,
            'code': self.handle_code_action
        }
        
        handler = handlers.get(action_type)
        if not handler:
            print(f"Unknown action type: {action_type}")
            return False
        
        return handler(analysis, original_email)

