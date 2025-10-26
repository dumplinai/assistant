#!/usr/bin/env python3
"""
ADW Plan & Build Workflow

This is the main workflow that:
1. Classifies a GitHub issue (/chore, /bug, or /feature)
2. Generates an implementation plan
3. Creates a branch
4. Implements the plan
5. Creates commits
6. Opens a pull request
"""

import sys
from typing import Optional

from .data_types import AgentTemplateRequest, GitHubIssue, WorkflowState
from .agent import execute_template
from .github import GitHubClient, GitClient
from .utils import (
    generate_adw_id,
    setup_workflow_logger,
    format_issue_message,
    extract_plan_file_path,
    validate_dependencies,
    load_env_file
)

# Agent names
AGENT_CLASSIFIER = "sdlc_classifier"
AGENT_PLANNER = "sdlc_planner"
AGENT_BRANCH_CREATOR = "sdlc_branch_creator"
AGENT_IMPLEMENTOR = "sdlc_implementor"
AGENT_COMMITTER_PLAN = "sdlc_committer_plan"
AGENT_COMMITTER_IMPL = "sdlc_committer_impl"
AGENT_PR_CREATOR = "sdlc_pr_creator"


def main(issue_number: int) -> None:
    """
    Execute the ADW workflow for a given issue number.

    Args:
        issue_number: The GitHub issue number to process
    """
    # Load environment
    load_env_file()

    # Validate dependencies
    valid, errors = validate_dependencies()
    if not valid:
        print("❌ Dependency validation failed:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    # Generate ADW ID
    adw_id = generate_adw_id()
    logger = setup_workflow_logger(adw_id)

    logger.info(f"🚀 Starting ADW workflow")
    logger.info(f"ADW ID: {adw_id}")
    logger.info(f"Issue: #{issue_number}")

    try:
        # Initialize clients
        gh = GitHubClient()
        git = GitClient()

        # Get issue data
        logger.info("📥 Fetching issue data...")
        issue = gh.get_issue(issue_number)
        logger.info(f"Issue title: {issue.title}")

        # Initialize workflow state
        state = WorkflowState(
            adw_id=adw_id,
            issue_number=issue_number,
            issue=issue
        )

        # Post initial comment
        gh.post_issue_comment(
            issue_number,
            format_issue_message(adw_id, "Workflow", "🚀 ADW workflow started")
        )

        # Step 1: Classify issue
        logger.info("🔍 Step 1: Classifying issue...")
        state = classify_issue(state, gh)
        logger.info(f"Issue type: {state.issue_type}")
        logger.info(f"Issue command: {state.issue_command}")

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_CLASSIFIER,
                f"Issue classified as: **{state.issue_type}**",
                state.classifier_session_id
            )
        )

        # Step 2: Generate plan
        logger.info("📝 Step 2: Generating implementation plan...")
        state = generate_plan(state, gh)
        logger.info(f"Plan file: {state.plan_file_path}")

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_PLANNER,
                f"Implementation plan created: `{state.plan_file_path}`",
                state.planner_session_id
            )
        )

        # Step 3: Commit the plan
        logger.info("💾 Step 3: Committing plan...")
        commit_plan(state, git, gh)

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_COMMITTER_PLAN,
                "✅ Implementation plan committed"
            )
        )

        # Step 4: Create branch
        logger.info("🌿 Step 4: Creating feature branch...")
        state = create_branch(state, gh)
        logger.info(f"Branch: {state.branch_name}")

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_BRANCH_CREATOR,
                f"Working on branch: `{state.branch_name}`",
                state.branch_creator_session_id
            )
        )

        # Step 5: Implement the plan
        logger.info("⚙️ Step 5: Implementing the plan...")
        state = implement_plan(state, gh)

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_IMPLEMENTOR,
                "✅ Implementation complete",
                state.implementor_session_id
            )
        )

        # Step 6: Commit implementation
        logger.info("💾 Step 6: Committing implementation...")
        commit_implementation(state, git, gh)

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_COMMITTER_IMPL,
                "✅ Implementation committed"
            )
        )

        # Step 7: Create pull request
        logger.info("🔀 Step 7: Creating pull request...")
        state = create_pull_request(state, gh)
        logger.info(f"PR URL: {state.pr_url}")

        gh.post_issue_comment(
            issue_number,
            format_issue_message(
                adw_id,
                AGENT_PR_CREATOR,
                f"Pull request created: {state.pr_url}"
            )
        )

        logger.info("✅ ADW workflow completed successfully!")
        logger.info(f"PR: {state.pr_url}")

    except Exception as e:
        logger.error(f"❌ Workflow failed: {str(e)}")
        try:
            gh.post_issue_comment(
                issue_number,
                format_issue_message(adw_id, "Workflow", f"❌ Workflow failed: {str(e)}")
            )
        except:
            pass
        sys.exit(1)


def classify_issue(state: WorkflowState, gh: GitHubClient) -> WorkflowState:
    """Step 1: Classify the issue type."""
    request = AgentTemplateRequest(
        agent_name=AGENT_CLASSIFIER,
        slash_command="/classify_issue",
        args=[state.issue.to_json_str()],
        adw_id=state.adw_id,
        model="sonnet"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error classifying issue: {response.error}")

    # Extract issue command from output
    issue_command = response.raw_output.strip()
    if issue_command not in ["/chore", "/bug", "/feature"]:
        raise ValueError(f"Invalid command selected: {issue_command}")

    # Convert to issue type (without slash)
    issue_type = issue_command[1:]  # Remove leading slash

    state.issue_command = issue_command
    state.issue_type = issue_type
    state.classifier_session_id = response.session_id

    return state


def generate_plan(state: WorkflowState, gh: GitHubClient) -> WorkflowState:
    """Step 2: Generate implementation plan."""
    # Combine title and body for context
    issue_context = f"{state.issue.title}\n\n{state.issue.body or ''}"

    request = AgentTemplateRequest(
        agent_name=AGENT_PLANNER,
        slash_command=state.issue_command,
        args=[issue_context],
        adw_id=state.adw_id,
        model="sonnet"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error generating plan: {response.error}")

    # Extract plan file path from output
    plan_file_path = extract_plan_file_path(response.raw_output)
    if not plan_file_path:
        # Try using the find_plan_file slash command
        find_request = AgentTemplateRequest(
            agent_name=f"{AGENT_PLANNER}_file_finder",
            slash_command="/find_plan_file",
            args=[response.raw_output],
            adw_id=state.adw_id,
            model="haiku"
        )
        find_response = execute_template(find_request)
        if find_response.success:
            plan_file_path = find_response.raw_output.strip()

    if not plan_file_path or plan_file_path == "0":
        raise ValueError("No plan file found in planner output")

    state.plan_file_path = plan_file_path
    state.planner_session_id = response.session_id

    return state


def commit_plan(state: WorkflowState, git: GitClient, gh: GitHubClient) -> None:
    """Step 3: Commit the plan file."""
    request = AgentTemplateRequest(
        agent_name=AGENT_COMMITTER_PLAN,
        slash_command="/commit",
        args=[AGENT_PLANNER, state.issue_type, state.issue.to_json_str()],
        adw_id=state.adw_id,
        model="haiku"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error committing plan: {response.error}")


def create_branch(state: WorkflowState, gh: GitHubClient) -> WorkflowState:
    """Step 4: Create a feature branch."""
    request = AgentTemplateRequest(
        agent_name=AGENT_BRANCH_CREATOR,
        slash_command="/generate_branch_name",
        args=[state.issue_type, state.adw_id, state.issue.to_json_str()],
        adw_id=state.adw_id,
        model="haiku"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error creating branch: {response.error}")

    # Extract branch name from output
    branch_name = response.raw_output.strip().split('\n')[-1].strip()

    state.branch_name = branch_name
    state.branch_creator_session_id = response.session_id

    return state


def implement_plan(state: WorkflowState, gh: GitHubClient) -> WorkflowState:
    """Step 5: Implement the plan."""
    request = AgentTemplateRequest(
        agent_name=AGENT_IMPLEMENTOR,
        slash_command="/implement",
        args=[state.plan_file_path],
        adw_id=state.adw_id,
        model="sonnet"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error implementing plan: {response.error}")

    state.implementor_session_id = response.session_id

    return state


def commit_implementation(state: WorkflowState, git: GitClient, gh: GitHubClient) -> None:
    """Step 6: Commit the implementation."""
    request = AgentTemplateRequest(
        agent_name=AGENT_COMMITTER_IMPL,
        slash_command="/commit",
        args=[AGENT_IMPLEMENTOR, state.issue_type, state.issue.to_json_str()],
        adw_id=state.adw_id,
        model="haiku"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error committing implementation: {response.error}")


def create_pull_request(state: WorkflowState, gh: GitHubClient) -> WorkflowState:
    """Step 7: Create a pull request."""
    request = AgentTemplateRequest(
        agent_name=AGENT_PR_CREATOR,
        slash_command="/pull_request",
        args=[
            state.branch_name,
            state.issue.to_json_str(),
            state.plan_file_path,
            state.adw_id
        ],
        adw_id=state.adw_id,
        model="haiku"
    )

    response = execute_template(request)
    if not response.success:
        raise RuntimeError(f"Error creating PR: {response.error}")

    # Extract PR URL from output
    pr_url = None
    for line in response.raw_output.split('\n'):
        if 'github.com' in line and '/pull/' in line:
            pr_url = line.strip()
            break

    if not pr_url:
        pr_url = response.raw_output.strip().split('\n')[-1].strip()

    state.pr_url = pr_url

    return state


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m adws.adw_plan_build <issue_number>")
        sys.exit(1)

    try:
        issue_num = int(sys.argv[1])
        main(issue_num)
    except ValueError:
        print("Error: Issue number must be an integer")
        sys.exit(1)
