"""
Gmail API service for reading incoming emails
"""
import json
import os
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import config

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.modify', 
          'https://www.googleapis.com/auth/gmail.send']


def _creds_from_env():
    """
    Load credentials from env (for serverless e.g. Vercel).
    Requires GMAIL_TOKEN_JSON; GMAIL_CREDENTIALS_JSON only needed for refresh.
    """
    token_json = os.getenv('GMAIL_TOKEN_JSON')
    if not token_json:
        return None
    try:
        creds = Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)
        return creds
    except Exception:
        return None


def _creds_from_files():
    """Load credentials from token.json / credentials.json (local use)."""
    token_file = 'token.json'
    if not os.path.exists(token_file):
        return None
    try:
        return Credentials.from_authorized_user_file(token_file, SCOPES)
    except Exception:
        return None


class GmailService:
    """Service for interacting with Gmail API"""
    
    def __init__(self):
        self.service = None
        self.credentials = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate and build Gmail service (files or env for serverless)."""
        creds = _creds_from_env() or _creds_from_files()
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                # On serverless we don't persist refreshed token; next cold start uses same env
            else:
                # Need full OAuth flow (local only)
                creds_json = os.getenv('GMAIL_CREDENTIALS_JSON')
                if creds_json:
                    try:
                        client_config = json.loads(creds_json)
                        flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
                        creds = flow.run_local_server(port=0)
                    except Exception as e:
                        raise ValueError(
                            "Invalid GMAIL_CREDENTIALS_JSON or OAuth flow not possible in this environment. "
                            "Run OAuth once locally, then set GMAIL_TOKEN_JSON."
                        ) from e
                elif os.path.exists(config.GMAIL_CREDENTIALS_FILE):
                    flow = InstalledAppFlow.from_client_secrets_file(
                        config.GMAIL_CREDENTIALS_FILE, SCOPES)
                    creds = flow.run_local_server(port=0)
                else:
                    raise FileNotFoundError(
                        f"Credentials not found. Set GMAIL_TOKEN_JSON (and optionally GMAIL_CREDENTIALS_JSON) "
                        f"or provide {config.GMAIL_CREDENTIALS_FILE} for local OAuth."
                    )
            
            # Save to file only when running locally (not serverless)
            if not os.getenv('GMAIL_TOKEN_JSON'):
                token_file = 'token.json'
                with open(token_file, 'w') as token:
                    token.write(creds.to_json())
        
        self.credentials = creds
        self.service = build('gmail', 'v1', credentials=creds)
    
    def get_unread_emails(self, query=None, max_results=10):
        """
        Get unread emails from inbox, filtered by allowed server domains
        
        Args:
            query: Gmail search query (default: config.EMAIL_QUERY)
            max_results: Maximum number of emails to retrieve
        
        Returns:
            List of email message objects from allowed servers only
        """
        if query is None:
            query = config.EMAIL_QUERY
        
        try:
            # List messages
            results = self.service.users().messages().list(
                userId='me', q=query, maxResults=max_results).execute()
            messages = results.get('messages', [])
            
            if not messages:
                return []
            
            # Get full message details and filter by server domain
            email_list = []
            for msg in messages:
                message = self.service.users().messages().get(
                    userId='me', id=msg['id'], format='full').execute()
                
                # Extract email content to check server domain
                email_content = self.extract_email_content(message)
                server_domain = email_content.get('server', '').lower()
                sender_from_header = email_content.get('from', '')
                sender_email = self._extract_email_address(sender_from_header).lower()
                
                # Filter by allowed server domains
                if config.ALLOWED_SERVER_DOMAINS:
                    # Check if server domain OR full email address is in allowed list
                    # This allows both domain-based (alerts.example.com) and email-based (user@gmail.com) filtering
                    sender_allowed = sender_email in config.ALLOWED_SERVER_DOMAINS
                    domain_allowed = server_domain in config.ALLOWED_SERVER_DOMAINS
                    
                    if sender_allowed or domain_allowed:
                        email_list.append(message)
                    else:
                        print(f"Skipping email from {sender_email} (domain: {server_domain}) - not in allowed servers list")
                else:
                    # If no allowed servers configured, process all emails
                    email_list.append(message)
            
            return email_list
        
        except HttpError as error:
            print(f'An error occurred: {error}')
            return []
    
    def extract_email_content(self, message):
        """
        Extract subject and body text from email message
        
        Args:
            message: Gmail message object
        
        Returns:
            dict with 'subject', 'body', 'from', 'date', 'message_id'
        """
        payload = message.get('payload', {})
        headers = payload.get('headers', [])
        
        # Extract headers
        subject = ''
        sender = ''
        date = ''
        
        for header in headers:
            name = header.get('name', '').lower()
            if name == 'subject':
                subject = header.get('value', '')
            elif name == 'from':
                sender = header.get('value', '')
            elif name == 'date':
                date = header.get('value', '')
        
        # Extract body
        body = self._extract_body(payload)
        
        return {
            'subject': subject,
            'body': body,
            'from': sender,
            'date': date,
            'message_id': message.get('id', ''),
            'server': self._extract_server(sender)
        }
    
    def _extract_body(self, payload):
        """Recursively extract body text from email payload"""
        body = ''
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('mimeType') == 'text/plain':
                    data = part.get('body', {}).get('data', '')
                    if data:
                        body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                elif part.get('mimeType') == 'text/html':
                    # Fallback to HTML if plain text not available
                    if not body:
                        data = part.get('body', {}).get('data', '')
                        if data:
                            body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                elif 'parts' in part:
                    # Recursive call for multipart messages
                    body += self._extract_body(part)
        else:
            # Single part message
            if payload.get('mimeType') == 'text/plain':
                data = payload.get('body', {}).get('data', '')
                if data:
                    body = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            elif payload.get('mimeType') == 'text/html':
                data = payload.get('body', {}).get('data', '')
                if data:
                    body = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
        
        return body.strip()
    
    def _extract_server(self, sender_email):
        """Extract server/domain from sender email"""
        # Extract email address if From header contains display name (e.g., "Name <email@domain.com>")
        email_address = self._extract_email_address(sender_email)
        if '@' in email_address:
            return email_address.split('@')[1]
        return 'unknown'
    
    def _extract_email_address(self, from_header):
        """Extract email address from From header, handling display names"""
        # Handle format: "Display Name <email@domain.com>" or just "email@domain.com"
        if '<' in from_header and '>' in from_header:
            # Extract email from angle brackets
            start = from_header.find('<') + 1
            end = from_header.find('>')
            return from_header[start:end].strip()
        # Already just an email address
        return from_header.strip()
    
    def mark_as_read(self, message_id):
        """Mark email as read"""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            return True
        except HttpError as error:
            print(f'Error marking email as read: {error}')
            return False
    
    def send_email(self, to_email, subject, body):
        """
        Send email using Gmail API
        
        Args:
            to_email: Recipient email address(es) - can be a single email string or comma-separated string
            subject: Email subject
            body: Email body (plain text)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            message = MIMEText(body)
            # Support both single email and comma-separated multiple emails
            message['to'] = to_email if isinstance(to_email, str) else ', '.join(to_email)
            message['from'] = config.SENDER_EMAIL
            message['subject'] = subject
            
            raw_message = base64.urlsafe_b64encode(
                message.as_bytes()).decode('utf-8')
            
            send_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            print(f"Email sent successfully. Message ID: {send_message['id']}")
            return True
        
        except HttpError as error:
            print(f'An error occurred while sending email: {error}')
            return False

