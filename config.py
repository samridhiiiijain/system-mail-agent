"""
Configuration file for System Mail Agent
"""
import os
from dotenv import load_dotenv

load_dotenv()

# API Configuration
GMAIL_CREDENTIALS_FILE = os.getenv('GMAIL_CREDENTIALS_FILE', 'credentials.json')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
SENDER_EMAIL = os.getenv('SENDER_EMAIL', '')

# Team Lead Email Mappings (comma-separated for multiple recipients)
TEAM_LEADS = {
    're-hit': ', '.join([email.strip() for email in os.getenv('REHIT_TEAM_LEAD', 'rehit-team-lead@example.com').split(',') if email.strip()]),
    'backend': ', '.join([email.strip() for email in os.getenv('BACKEND_TEAM_LEAD', 'backend-team-lead@example.com').split(',') if email.strip()]),
    'code': ', '.join([email.strip() for email in os.getenv('CODE_TEAM_LEAD', 'code-team-lead@example.com').split(',') if email.strip()]),
}

# LLM Configuration

GEMINI_MODEL = 'gemini-2.5-flash'  # Fast and stable, good for email analysis
# Alternatives: 'gemini-2.0-flash-001' (stable), 'gemini-2.5-pro' (advanced), 'gemini-pro-latest' (compatibility)

LLM_TEMPERATURE = 0.3

# Email Query Configuration (Gmail search query)
EMAIL_QUERY = 'is:unread label:inbox'  # Modify as needed for your alert emails

# Allowed Server Domains Configuration
ALLOWED_SERVER_DOMAINS = os.getenv('ALLOWED_SERVER_DOMAINS', '').split(',')
ALLOWED_SERVER_DOMAINS = [domain.strip().lower() for domain in ALLOWED_SERVER_DOMAINS if domain.strip()]

# Re-hit Configuration
REHIT_ENDPOINTS = {}
rehit_config = os.getenv('REHIT_ENDPOINTS', '')
if rehit_config:
    for pair in rehit_config.split(','):
        if ':' in pair:
            server, endpoint = pair.split(':', 1)
            REHIT_ENDPOINTS[server.strip().lower()] = endpoint.strip()

# Polling Configuration (for 24/7 operation)
POLL_INTERVAL_SECONDS = int(os.getenv('POLL_INTERVAL_SECONDS', '60'))  # Check for new emails every 60 seconds

# Crash Recovery Configuration
MAX_RESTART_ATTEMPTS = int(os.getenv('MAX_RESTART_ATTEMPTS', '3'))  # Maximum restart attempts before alerting
# Main lead emails for crash notifications (comma-separated)
MAIN_LEAD_EMAILS = [email.strip() for email in os.getenv('MAIN_LEAD_EMAIL', '').split(',') if email.strip()]
RESTART_STATE_FILE = 'restart_state.json'  # File to track restart attempts

