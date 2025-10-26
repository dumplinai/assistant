"""Claude Code agent interface for the ADW system."""

import json
import subprocess
from pathlib import Path
from typing import Optional

from .data_types import AgentTemplateRequest, AgentTemplateResponse
from .utils import get_env, get_project_root, get_agents_dir


class ClaudeCodeAgent:
    """Interface to Claude Code CLI for executing slash commands."""

    def __init__(self):
        self.claude_path = get_env("CLAUDE_CODE_PATH", "claude")
        self.anthropic_api_key = get_env("ANTHROPIC_API_KEY")

        if not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")

    def _build_prompt(self, slash_command: str, args: list[str]) -> str:
        """Build a prompt with slash command and arguments."""
        if not args:
            return slash_command

        # Build the command with arguments
        # Format: /command arg1 arg2 arg3
        cmd_parts = [slash_command] + args
        return " ".join(cmd_parts)

    def _run_claude_command(self, prompt: str, model: str = "sonnet") -> tuple[str, Optional[str]]:
        """Run Claude Code CLI with a prompt."""
        # Map model names to CLI arguments
        model_map = {
            "opus": "opus",
            "sonnet": "sonnet",
            "haiku": "haiku"
        }
        model_arg = model_map.get(model, "sonnet")

        env = {
            **subprocess.os.environ.copy(),
            "ANTHROPIC_API_KEY": self.anthropic_api_key
        }

        try:
            result = subprocess.run(
                [self.claude_path, "-p", prompt, "-m", model_arg],
                cwd=get_project_root(),
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
                env=env
            )

            # Claude Code might return non-zero but still have output
            output = result.stdout.strip()
            error = result.stderr.strip() if result.returncode != 0 else None

            return output, error

        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Claude Code command timed out after 600 seconds")
        except Exception as e:
            raise RuntimeError(f"Claude Code execution failed: {str(e)}")

    def _save_agent_output(self, adw_id: str, agent_name: str, output: str, session_id: Optional[str] = None) -> None:
        """Save agent output to files."""
        agent_dir = get_agents_dir(adw_id) / agent_name
        agent_dir.mkdir(parents=True, exist_ok=True)

        # Save raw output
        raw_output_file = agent_dir / "raw_output.txt"
        with open(raw_output_file, 'w', encoding='utf-8') as f:
            f.write(output)

        # Save JSONL format for compatibility
        jsonl_file = agent_dir / "raw_output.jsonl"
        with open(jsonl_file, 'a', encoding='utf-8') as f:
            entry = {
                "timestamp": subprocess.os.popen("date -u +%Y-%m-%dT%H:%M:%SZ").read().strip(),
                "agent_name": agent_name,
                "session_id": session_id,
                "output": output
            }
            f.write(json.dumps(entry) + '\n')

    def execute_template(self, request: AgentTemplateRequest) -> AgentTemplateResponse:
        """Execute a slash command template and return the response."""
        try:
            # Build the prompt
            prompt = self._build_prompt(request.slash_command, request.args)

            # Execute the command
            output, error = self._run_claude_command(prompt, request.model)

            # Extract session ID if present (optional)
            session_id = None
            # Try to extract session from output if Claude Code provides it
            # This is a placeholder - actual implementation depends on Claude Code's output format

            # Save output
            self._save_agent_output(request.adw_id, request.agent_name, output, session_id)

            # Determine success
            success = error is None and output

            return AgentTemplateResponse(
                success=success,
                agent_name=request.agent_name,
                raw_output=output,
                session_id=session_id,
                error=error
            )

        except Exception as e:
            return AgentTemplateResponse(
                success=False,
                agent_name=request.agent_name,
                raw_output="",
                error=str(e)
            )


def execute_template(request: AgentTemplateRequest) -> AgentTemplateResponse:
    """Convenience function to execute a template."""
    agent = ClaudeCodeAgent()
    return agent.execute_template(request)
