"""GitHub operations for the ADW system."""

import json
import subprocess
from typing import Optional
from pathlib import Path

from .data_types import GitHubIssue, GitHubComment
from .utils import get_env, get_repo_info, get_project_root


class GitHubClient:
    """Client for GitHub operations using gh CLI."""

    def __init__(self):
        self.owner, self.repo = get_repo_info()
        self.github_pat = get_env("GITHUB_PAT")

        if not self.github_pat:
            raise ValueError("GITHUB_PAT environment variable is required")

    def _run_gh_command(self, args: list[str], input_data: Optional[str] = None) -> str:
        """Run a gh CLI command."""
        env = {
            **subprocess.os.environ.copy(),
            "GH_TOKEN": self.github_pat
        }

        try:
            result = subprocess.run(
                ["gh"] + args,
                cwd=get_project_root(),
                capture_output=True,
                text=True,
                check=True,
                env=env,
                input=input_data
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"GitHub CLI error: {e.stderr}")

    def get_issue(self, issue_number: int) -> GitHubIssue:
        """Get an issue by number."""
        output = self._run_gh_command([
            "issue", "view", str(issue_number),
            "--json", "number,title,body,state,url",
            "--repo", f"{self.owner}/{self.repo}"
        ])
        data = json.loads(output)
        return GitHubIssue(
            number=data["number"],
            title=data["title"],
            body=data.get("body", ""),
            state=data["state"],
            html_url=data.get("url")
        )

    def list_open_issues(self) -> list[GitHubIssue]:
        """List all open issues."""
        output = self._run_gh_command([
            "issue", "list",
            "--state", "open",
            "--json", "number,title,body,state,url",
            "--limit", "100",
            "--repo", f"{self.owner}/{self.repo}"
        ])
        data = json.loads(output)
        return [
            GitHubIssue(
                number=item["number"],
                title=item["title"],
                body=item.get("body", ""),
                state=item["state"],
                html_url=item.get("url")
            )
            for item in data
        ]

    def get_issue_comments(self, issue_number: int) -> list[GitHubComment]:
        """Get all comments for an issue."""
        output = self._run_gh_command([
            "issue", "view", str(issue_number),
            "--json", "comments",
            "--repo", f"{self.owner}/{self.repo}"
        ])
        data = json.loads(output)
        comments = data.get("comments", [])

        return [
            GitHubComment(
                id=comment["id"],
                body=comment["body"],
                user=comment["author"],
                created_at=comment["createdAt"],
                html_url=comment.get("url")
            )
            for comment in comments
        ]

    def post_issue_comment(self, issue_number: int, body: str) -> None:
        """Post a comment on an issue."""
        self._run_gh_command([
            "issue", "comment", str(issue_number),
            "--body", body,
            "--repo", f"{self.owner}/{self.repo}"
        ])

    def has_adw_comment(self, issue_number: int, adw_keyword: str = "adw") -> bool:
        """Check if an issue has a comment containing the ADW trigger keyword."""
        comments = self.get_issue_comments(issue_number)
        return any(adw_keyword.lower() in comment.body.lower() for comment in comments)

    def has_adw_label(self, issue_number: int, label: str = "adw") -> bool:
        """Check if an issue has the ADW label."""
        output = self._run_gh_command([
            "issue", "view", str(issue_number),
            "--json", "labels",
            "--repo", f"{self.owner}/{self.repo}"
        ])
        data = json.loads(output)
        labels = data.get("labels", [])
        return any(label.lower() == lbl["name"].lower() for lbl in labels)

    def find_issues_with_adw_trigger(self, keyword: str = "adw") -> list[GitHubIssue]:
        """Find open issues that have ADW trigger (comment or label)."""
        issues = self.list_open_issues()
        triggered_issues = []

        for issue in issues:
            # Check for label first (faster)
            if self.has_adw_label(issue.number, keyword):
                triggered_issues.append(issue)
                continue

            # Check for comment
            if self.has_adw_comment(issue.number, keyword):
                triggered_issues.append(issue)

        return triggered_issues

    def issue_already_processed(self, issue_number: int, adw_id: str) -> bool:
        """Check if an issue has already been processed by checking for ADW ID in comments."""
        comments = self.get_issue_comments(issue_number)
        return any(f"`{adw_id}`" in comment.body for comment in comments)


class GitClient:
    """Client for Git operations."""

    def __init__(self):
        self.project_root = get_project_root()

    def _run_git_command(self, args: list[str]) -> str:
        """Run a git command."""
        try:
            result = subprocess.run(
                ["git"] + args,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Git error: {e.stderr}")

    def get_current_branch(self) -> str:
        """Get the current git branch name."""
        return self._run_git_command(["branch", "--show-current"])

    def checkout_branch(self, branch_name: str, create: bool = True) -> None:
        """Checkout a branch, optionally creating it."""
        args = ["checkout"]
        if create:
            args.append("-b")
        args.append(branch_name)
        self._run_git_command(args)

    def add_all(self) -> None:
        """Stage all changes."""
        self._run_git_command(["add", "."])

    def commit(self, message: str) -> None:
        """Create a commit."""
        self._run_git_command(["commit", "-m", message])

    def push(self, branch: Optional[str] = None, set_upstream: bool = True) -> None:
        """Push to remote."""
        args = ["push"]
        if set_upstream:
            args.append("-u")
            args.append("origin")
            if branch:
                args.append(branch)
            else:
                args.append(self.get_current_branch())
        self._run_git_command(args)

    def has_changes(self) -> bool:
        """Check if there are uncommitted changes."""
        status = self._run_git_command(["status", "--porcelain"])
        return bool(status.strip())

    def get_default_branch(self) -> str:
        """Get the default branch name (usually main or master)."""
        try:
            # Try to get from remote
            output = self._run_git_command(["remote", "show", "origin"])
            for line in output.split('\n'):
                if 'HEAD branch' in line:
                    return line.split(':')[1].strip()
        except:
            pass

        # Fallback to common names
        for branch in ['main', 'master']:
            try:
                self._run_git_command(["rev-parse", "--verify", branch])
                return branch
            except:
                continue

        return "main"  # Final fallback
