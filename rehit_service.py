"""
Re-hit service for triggering re-hits on specific servers
"""
import requests
import subprocess
import config
from typing import Optional, Dict, Tuple


class RehitService:
    """Service for triggering re-hits on servers"""
    
    def __init__(self):
        self.endpoints = config.REHIT_ENDPOINTS
    
    def trigger_rehit(self, server_domain: str, email_data: Optional[Dict] = None) -> Tuple[bool, str]:
        """
        Trigger a re-hit on the specified server
        
        Args:
            server_domain: Domain of the server to re-hit (e.g., 'example.com')
            email_data: Optional email data for context
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        server_domain = server_domain.lower()
        
        # Check if server has a configured endpoint
        if server_domain not in self.endpoints:
            return False, f"No re-hit endpoint configured for server: {server_domain}"
        
        endpoint = self.endpoints[server_domain]
        
        print(f"Triggering re-hit on server: {server_domain}")
        print(f"Using endpoint/command: {endpoint}")
        
        # Determine if endpoint is a URL (HTTP/HTTPS) or a command
        if endpoint.startswith('http://') or endpoint.startswith('https://'):
            return self._trigger_http_rehit(endpoint, email_data)
        else:
            return self._trigger_command_rehit(endpoint, email_data)
    
    def _trigger_http_rehit(self, url: str, email_data: Optional[Dict] = None) -> Tuple[bool, str]:
        """
        Trigger re-hit via HTTP/HTTPS endpoint
        
        Args:
            url: HTTP/HTTPS endpoint URL
            email_data: Optional email data for context
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Prepare request payload
            payload = {}
            if email_data:
                payload = {
                    'subject': email_data.get('subject', ''),
                    'from': email_data.get('from', ''),
                    'server': email_data.get('server', ''),
                    'body_preview': email_data.get('body', '')[:500] if email_data.get('body') else ''
                }
            
            # Make POST request to trigger re-hit
            response = requests.post(
                url,
                json=payload,
                timeout=30,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code in [200, 201, 202]:
                return True, f"Re-hit triggered successfully. Response: {response.status_code}"
            else:
                return False, f"Re-hit request failed. Status: {response.status_code}, Response: {response.text[:200]}"
        
        except requests.exceptions.Timeout:
            return False, "Re-hit request timed out"
        except requests.exceptions.ConnectionError:
            return False, f"Failed to connect to re-hit endpoint: {url}"
        except Exception as e:
            return False, f"Error triggering HTTP re-hit: {str(e)}"
    
    def _trigger_command_rehit(self, command: str, email_data: Optional[Dict] = None) -> Tuple[bool, str]:
        """
        Trigger re-hit via command execution
        
        Args:
            command: Command to execute (e.g., 'curl -X POST https://server.com/retry')
            email_data: Optional email data for context
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Prepare environment variables if email data provided
            env = None
            if email_data:
                env = {
                    'REHIT_SUBJECT': email_data.get('subject', ''),
                    'REHIT_FROM': email_data.get('from', ''),
                    'REHIT_SERVER': email_data.get('server', ''),
                }
            
            # Execute command
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,
                env=env
            )
            
            if result.returncode == 0:
                return True, f"Re-hit command executed successfully. Output: {result.stdout[:200]}"
            else:
                return False, f"Re-hit command failed. Exit code: {result.returncode}, Error: {result.stderr[:200]}"
        
        except subprocess.TimeoutExpired:
            return False, "Re-hit command timed out"
        except Exception as e:
            return False, f"Error executing re-hit command: {str(e)}"
    
    def is_server_configured(self, server_domain: str) -> bool:
        """
        Check if a server has a re-hit endpoint configured
        
        Args:
            server_domain: Domain of the server to check
        
        Returns:
            True if server has endpoint configured, False otherwise
        """
        return server_domain.lower() in self.endpoints
    
    def get_configured_servers(self) -> list:
        """
        Get list of all configured server domains
        
        Returns:
            List of server domains with re-hit endpoints
        """
        return list(self.endpoints.keys())

