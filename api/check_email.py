"""
Vercel serverless handler: run one email check cycle.
Triggered by Vercel Cron every 5 minutes or by GET /api/check_email.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

# Ensure project root is on path (parent of api/)
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)


def run_one_cycle():
    """Run a single check-and-process cycle; returns (processed_count, error_message)."""
    import config
    from gmail_service import GmailService
    from llm_service import LLMService
    from action_handler import ActionHandler
    from main import process_incoming_emails

    gmail_service = GmailService()
    llm_service = LLMService()
    action_handler = ActionHandler(gmail_service)
    processed = process_incoming_emails(gmail_service, llm_service, action_handler)
    return processed, None


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Optional: require cron secret for non-Vercel callers (Vercel Cron sends User-Agent "vercel-cron/1.0")
        cron_secret = os.getenv('CRON_SECRET')
        is_vercel_cron = (self.headers.get('User-Agent') or '').startswith('vercel-cron/')
        if cron_secret and not is_vercel_cron:
            auth = self.headers.get('Authorization') or self.headers.get('x-cron-secret', '')
            if auth != f'Bearer {cron_secret}' and auth != cron_secret:
                self.send_response(401)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Unauthorized'}).encode('utf-8'))
                return

        try:
            processed, err = run_one_cycle()
            if err:
                self.send_response(500)
                body = {'error': err, 'processed': 0}
            else:
                self.send_response(200)
                body = {'ok': True, 'processed': processed}
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(body).encode('utf-8'))
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': str(e), 'processed': 0}).encode('utf-8'))
