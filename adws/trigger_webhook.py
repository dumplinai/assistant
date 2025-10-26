#!/usr/bin/env python3
"""
ADW Webhook Trigger

HTTP server that receives GitHub webhook events and triggers ADW workflows.
"""

import os
import sys
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional

from .utils import load_env_file, validate_dependencies
from .adw_plan_build import main as run_workflow

try:
    from pyngrok import ngrok
    import subprocess
    import time
    NGROK_AVAILABLE = True
except ImportError:
    NGROK_AVAILABLE = False


# Configuration
PORT = int(os.getenv("PORT", "8001"))
ADW_KEYWORD = "adw"
USE_NGROK = os.getenv("USE_NGROK", "true").lower() in ("true", "1", "yes")
NGROK_DOMAIN = os.getenv("NGROK_DOMAIN", "ostrich-flexible-tahr.ngrok-free.app")


class WebhookHandler(BaseHTTPRequestHandler):
    """Handle GitHub webhook requests."""

    def do_POST(self):
        """Handle POST requests from GitHub webhooks."""
        if self.path != "/gh-webhook":
            self.send_error(404)
            return

        # Read request body
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        try:
            payload = json.loads(body.decode('utf-8'))
            event_type = self.headers.get('X-GitHub-Event', 'unknown')

            print(f"📨 Received webhook: {event_type}")

            # Process the event
            issue_number = self.process_webhook(event_type, payload)

            if issue_number:
                # Run workflow in background thread
                thread = threading.Thread(
                    target=self.run_workflow_async,
                    args=(issue_number,),
                    daemon=True
                )
                thread.start()

                self.send_response(202)  # Accepted
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {"status": "accepted", "issue": issue_number}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            else:
                self.send_response(200)  # OK but no action
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {"status": "ignored"}
                self.wfile.write(json.dumps(response).encode('utf-8'))

        except Exception as e:
            print(f"❌ Error processing webhook: {str(e)}")
            self.send_error(500, str(e))

    def do_GET(self):
        """Handle GET requests (health check)."""
        if self.path == "/health":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = {"status": "healthy", "service": "adw-webhook"}
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_error(404)

    def process_webhook(self, event_type: str, payload: dict) -> Optional[int]:
        """
        Process a webhook event and return issue number if should trigger ADW.

        Args:
            event_type: The GitHub event type (issues, issue_comment, etc.)
            payload: The webhook payload

        Returns:
            Issue number to process, or None to ignore
        """
        try:
            # Handle issue events
            if event_type == "issues":
                action = payload.get("action")
                if action not in ["opened", "reopened", "labeled"]:
                    return None

                issue = payload.get("issue", {})
                issue_number = issue.get("number")

                # Check for ADW label
                if action == "labeled":
                    label = payload.get("label", {})
                    if label.get("name", "").lower() == ADW_KEYWORD:
                        print(f"🎯 ADW label added to issue #{issue_number}")
                        return issue_number

                # Check issue body for trigger keyword
                body = issue.get("body", "")
                if ADW_KEYWORD.lower() in body.lower():
                    print(f"🎯 ADW keyword found in issue #{issue_number}")
                    return issue_number

            # Handle comment events
            elif event_type == "issue_comment":
                action = payload.get("action")
                if action != "created":
                    return None

                comment = payload.get("comment", {})
                issue = payload.get("issue", {})
                issue_number = issue.get("number")

                # Check comment body for trigger keyword
                body = comment.get("body", "")
                if ADW_KEYWORD.lower() in body.lower():
                    print(f"🎯 ADW keyword found in comment on issue #{issue_number}")
                    return issue_number

        except Exception as e:
            print(f"❌ Error parsing webhook payload: {str(e)}")

        return None

    def run_workflow_async(self, issue_number: int):
        """Run the workflow in a background thread."""
        try:
            print(f"🚀 Starting workflow for issue #{issue_number}")
            run_workflow(issue_number)
            print(f"✅ Workflow completed for issue #{issue_number}")
        except Exception as e:
            print(f"❌ Workflow failed for issue #{issue_number}: {str(e)}")

    def log_message(self, format, *args):
        """Suppress default request logging."""
        pass  # Comment this out if you want detailed request logs


def main():
    """Start the webhook server."""
    # Configure UTF-8 output for Windows
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace', line_buffering=True)

    print("🤖 ADW Webhook Server")
    print(f"Port: {PORT}")
    print(f"Trigger keyword: '{ADW_KEYWORD}'")
    print()

    # Load environment
    load_env_file()

    # Validate dependencies
    valid, errors = validate_dependencies()
    if not valid:
        print("❌ Dependency validation failed:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    print("✅ Dependencies validated")
    print(f"🌐 Starting server on http://localhost:{PORT}\n")
    print("Webhook endpoint: POST /gh-webhook")
    print("Health check: GET /health\n")

    # Instructions for ngrok setup
    if USE_NGROK:
        print("🚇 To expose this server publicly, run ngrok in a separate terminal:")
        print(f"   ngrok http --domain={NGROK_DOMAIN} {PORT}\n")
        print(f"📍 Your webhook URL will be:")
        print(f"   https://{NGROK_DOMAIN}/gh-webhook\n")

    try:
        server = HTTPServer(('0.0.0.0', PORT), WebhookHandler)
        print("✅ Server started. Waiting for webhooks...\n")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n⏹️  Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Server error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
