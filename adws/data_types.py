"""Data types for the ADW (Autonomous Development Workflow) system."""

from typing import Optional, Literal
from pydantic import BaseModel, Field


class GitHubIssue(BaseModel):
    """GitHub issue data structure."""
    number: int
    title: str
    body: Optional[str] = None
    state: str = "open"
    html_url: Optional[str] = None
    user: Optional[dict] = None

    def to_json_str(self) -> str:
        """Convert to JSON string for passing to agents."""
        return self.model_dump_json()


class GitHubComment(BaseModel):
    """GitHub comment data structure."""
    id: int
    body: str
    user: dict
    created_at: str
    html_url: Optional[str] = None


class AgentTemplateRequest(BaseModel):
    """Request to execute a Claude Code slash command template."""
    agent_name: str = Field(..., description="Name of the agent (used for directory structure)")
    slash_command: str = Field(..., description="The slash command to execute (e.g., /classify_issue)")
    args: list[str] = Field(default_factory=list, description="Arguments to pass to the slash command")
    adw_id: str = Field(..., description="Unique ADW workflow ID")
    model: Literal["opus", "sonnet", "haiku"] = Field(default="sonnet", description="Claude model to use")


class AgentTemplateResponse(BaseModel):
    """Response from executing a Claude Code slash command."""
    success: bool
    agent_name: str
    raw_output: str = Field(..., description="Raw text output from the agent")
    session_id: Optional[str] = None
    error: Optional[str] = None


class WorkflowState(BaseModel):
    """State tracking for ADW workflow execution."""
    adw_id: str
    issue_number: int
    issue: GitHubIssue
    issue_type: Optional[Literal["chore", "bug", "feature"]] = None
    issue_command: Optional[Literal["/chore", "/bug", "/feature"]] = None
    branch_name: Optional[str] = None
    plan_file_path: Optional[str] = None
    classifier_session_id: Optional[str] = None
    planner_session_id: Optional[str] = None
    branch_creator_session_id: Optional[str] = None
    implementor_session_id: Optional[str] = None
    pr_url: Optional[str] = None

    def __str__(self) -> str:
        """String representation for logging."""
        return (
            f"WorkflowState(adw_id={self.adw_id}, "
            f"issue=#{self.issue_number}, "
            f"type={self.issue_type}, "
            f"branch={self.branch_name}, "
            f"pr={self.pr_url})"
        )
