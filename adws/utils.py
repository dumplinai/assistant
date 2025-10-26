"""Utility functions for the ADW system."""

import os
import uuid
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime


def generate_adw_id() -> str:
    """Generate a unique 8-character ADW ID."""
    return str(uuid.uuid4())[:8]


def get_project_root() -> Path:
    """Get the project root directory (parent of adws/)."""
    return Path(__file__).parent.parent


def get_agents_dir(adw_id: str) -> Path:
    """Get the agents directory for a specific ADW ID."""
    agents_dir = get_project_root() / "agents" / adw_id
    agents_dir.mkdir(parents=True, exist_ok=True)
    return agents_dir


def get_specs_dir() -> Path:
    """Get the specs directory."""
    specs_dir = get_project_root() / "specs"
    specs_dir.mkdir(parents=True, exist_ok=True)
    return specs_dir


def get_workflow_log_path(adw_id: str) -> Path:
    """Get the execution log path for a workflow."""
    log_dir = get_agents_dir(adw_id) / "adw_plan_build"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "execution.log"


def setup_workflow_logger(adw_id: str) -> logging.Logger:
    """Set up a logger for a specific workflow."""
    logger = logging.getLogger(f"adw_{adw_id}")
    logger.setLevel(logging.INFO)

    # Remove existing handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter('%(message)s')
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # File handler
    log_path = get_workflow_log_path(adw_id)
    file_handler = logging.FileHandler(log_path, mode='a')
    file_handler.setLevel(logging.INFO)
    file_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)

    return logger


def load_env_file() -> dict:
    """Load environment variables from parent directory .env file."""
    env_vars = {}
    env_path = get_project_root().parent / ".env"

    if not env_path.exists():
        return env_vars

    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                # Remove quotes if present
                value = value.strip().strip('"').strip("'")
                env_vars[key.strip()] = value
                # Also set in os.environ
                os.environ[key.strip()] = value

    return env_vars


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """Get environment variable, loading from .env if needed."""
    value = os.getenv(key)
    if value is None:
        load_env_file()
        value = os.getenv(key, default)
    return value


def format_issue_message(adw_id: str, agent_name: str, message: str, session_id: Optional[str] = None) -> str:
    """Format a message to post to GitHub issue comments."""
    msg = f"**ADW** `{adw_id}` | **{agent_name}**\n\n{message}"
    if session_id:
        msg += f"\n\n<sub>Session: {session_id}</sub>"
    return msg


def slugify(text: str, max_length: int = 50) -> str:
    """Convert text to kebab-case slug."""
    import re
    # Convert to lowercase
    slug = text.lower()
    # Replace spaces and underscores with hyphens
    slug = re.sub(r'[\s_]+', '-', slug)
    # Remove special characters
    slug = re.sub(r'[^\w\-]', '', slug)
    # Remove consecutive hyphens
    slug = re.sub(r'-+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    # Truncate to max length
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip('-')
    return slug


def extract_plan_file_path(agent_output: str) -> Optional[str]:
    """Extract plan file path from agent output."""
    import re
    # Look for specs/*.md patterns
    pattern = r'specs/[\w\-]+\.md'
    match = re.search(pattern, agent_output)
    if match:
        return match.group(0)
    return None


def validate_dependencies() -> tuple[bool, list[str]]:
    """Validate that required tools are installed."""
    import shutil

    errors = []

    # Check Claude Code CLI
    claude_path = get_env("CLAUDE_CODE_PATH", "claude")
    if not shutil.which(claude_path):
        errors.append(f"Claude Code CLI not found at: {claude_path}")

    # Check GitHub CLI
    if not shutil.which("gh"):
        errors.append("GitHub CLI (gh) not found. Install from: https://cli.github.com/")

    # Check environment variables
    if not get_env("ANTHROPIC_API_KEY"):
        errors.append("ANTHROPIC_API_KEY not set in environment")

    if not get_env("GITHUB_PAT"):
        errors.append("GITHUB_PAT not set in environment")

    return (len(errors) == 0, errors)


def get_repo_info() -> tuple[str, str]:
    """Get GitHub repository owner and name from git remote."""
    import subprocess
    import re

    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=get_project_root(),
            capture_output=True,
            text=True,
            check=True
        )
        remote_url = result.stdout.strip()

        # Parse owner/repo from URL
        # Handle both SSH and HTTPS formats
        match = re.search(r'github\.com[:/]([^/]+)/([^/.]+)', remote_url)
        if match:
            owner = match.group(1)
            repo = match.group(2)
            return owner, repo

        raise ValueError(f"Could not parse GitHub repo from remote URL: {remote_url}")

    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Failed to get git remote: {e}")
