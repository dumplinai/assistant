"""Email tool for sending emails with optional attachments."""

import os
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional, Type, List
from pathlib import Path
from dotenv import load_dotenv

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path, override=True)


class EmailInput(BaseModel):
    """Input schema for sending an email."""
    to: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject line")
    body: str = Field(description="Email body content (can be plain text or HTML)")
    html: bool = Field(default=False, description="Whether the body is HTML formatted")
    attachments: Optional[List[str]] = Field(
        default=None,
        description="List of file paths to attach to the email"
    )
    cc: Optional[str] = Field(default=None, description="CC recipient email address")
    bcc: Optional[str] = Field(default=None, description="BCC recipient email address")


class SendEmailTool(BaseTool):
    """Tool for sending emails via SMTP."""

    name: str = "send_email"
    description: str = """Send an email to a recipient with optional attachments.

    Use this tool when you need to:
    - Send an email with a message
    - Send an email with file attachments (like Excel reports)
    - Send HTML formatted emails

    Required environment variables:
    - SMTP_HOST: SMTP server host (e.g., smtp.gmail.com)
    - SMTP_PORT: SMTP server port (e.g., 587 for TLS)
    - SMTP_USERNAME: Email account username
    - SMTP_PASSWORD: Email account password (or app password for Gmail)
    - SMTP_FROM_EMAIL: Sender email address
    """
    args_schema: Type[BaseModel] = EmailInput

    def _run(
        self,
        to: str,
        subject: str,
        body: str,
        html: bool = False,
        attachments: Optional[List[str]] = None,
        cc: Optional[str] = None,
        bcc: Optional[str] = None
    ) -> str:
        """Send an email with optional attachments."""

        # Get SMTP configuration from environment
        smtp_host = os.getenv("SMTP_HOST")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_username = os.getenv("SMTP_USERNAME")
        smtp_password = os.getenv("SMTP_PASSWORD")
        from_email = os.getenv("SMTP_FROM_EMAIL", smtp_username)

        # Validate configuration
        if not all([smtp_host, smtp_username, smtp_password]):
            return "Error: SMTP configuration is incomplete. Please set SMTP_HOST, SMTP_USERNAME, and SMTP_PASSWORD environment variables."

        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = to
            msg['Subject'] = subject

            if cc:
                msg['Cc'] = cc
            if bcc:
                msg['Bcc'] = bcc

            # Attach body
            if html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))

            # Attach files if provided
            attached_files = []
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                            encoders.encode_base64(part)
                            filename = os.path.basename(file_path)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename= {filename}'
                            )
                            msg.attach(part)
                            attached_files.append(filename)
                    else:
                        return f"Error: Attachment file not found: {file_path}"

            # Build recipient list
            recipients = [to]
            if cc:
                recipients.append(cc)
            if bcc:
                recipients.append(bcc)

            # Send email
            context = ssl.create_default_context()

            with smtplib.SMTP(smtp_host, smtp_port) as server:
                server.starttls(context=context)
                server.login(smtp_username, smtp_password)
                server.sendmail(from_email, recipients, msg.as_string())

            # Build success message
            result = f"Email sent successfully to {to}"
            if attached_files:
                result += f" with attachments: {', '.join(attached_files)}"

            return result

        except smtplib.SMTPAuthenticationError:
            return "Error: SMTP authentication failed. Please check your username and password."
        except smtplib.SMTPException as e:
            return f"Error sending email: {str(e)}"
        except Exception as e:
            return f"Unexpected error: {str(e)}"

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)


class ComposeEmailTool(BaseTool):
    """Tool for composing email drafts without sending."""

    name: str = "compose_email"
    description: str = """Compose an email draft and save it to a file.

    Use this tool when you need to:
    - Create an email draft for review before sending
    - Prepare an email template
    """
    args_schema: Type[BaseModel] = EmailInput

    def _run(
        self,
        to: str,
        subject: str,
        body: str,
        html: bool = False,
        attachments: Optional[List[str]] = None,
        cc: Optional[str] = None,
        bcc: Optional[str] = None
    ) -> str:
        """Compose an email draft and save it."""

        draft = {
            "to": to,
            "subject": subject,
            "body": body,
            "html": html,
            "cc": cc,
            "bcc": bcc,
            "attachments": attachments or []
        }

        # Create drafts directory
        drafts_dir = Path(__file__).parent.parent / "email_drafts"
        drafts_dir.mkdir(exist_ok=True)

        # Save draft
        import json
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        draft_file = drafts_dir / f"draft_{timestamp}.json"

        with open(draft_file, 'w') as f:
            json.dump(draft, f, indent=2)

        return f"""Email draft composed:
To: {to}
Subject: {subject}
CC: {cc or 'None'}
BCC: {bcc or 'None'}
Attachments: {len(attachments) if attachments else 0} files
Body preview: {body[:200]}{'...' if len(body) > 200 else ''}

Draft saved to: {draft_file}"""

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)
