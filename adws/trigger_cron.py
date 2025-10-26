#!/usr/bin/env python3
"""
ADW Cron Trigger

Polls GitHub for issues with ADW trigger keyword and processes them.
Runs continuously with a configurable polling interval.
"""

import time
import sys
from typing import Set

from .github import GitHubClient
from .utils import load_env_file, validate_dependencies
from .adw_plan_build import main as run_workflow


# Configuration
POLL_INTERVAL_SECONDS = 20  # How often to check for new issues
ADW_KEYWORD = "adw"  # Keyword to trigger ADW in comments or labels


def poll_and_process(processed_issues: Set[int]) -> Set[int]:
    """
    Poll GitHub for issues with ADW trigger and process new ones.

    Args:
        processed_issues: Set of issue numbers already processed

    Returns:
        Updated set of processed issue numbers
    """
    try:
        gh = GitHubClient()

        # Find issues with ADW trigger
        triggered_issues = gh.find_issues_with_adw_trigger(ADW_KEYWORD)

        for issue in triggered_issues:
            # Skip if already processed
            if issue.number in processed_issues:
                continue

            print(f"🎯 New ADW trigger found: #{issue.number} - {issue.title}")

            try:
                # Run the workflow
                run_workflow(issue.number)
                processed_issues.add(issue.number)
                print(f"✅ Completed workflow for issue #{issue.number}")

            except Exception as e:
                print(f"❌ Error processing issue #{issue.number}: {str(e)}")
                # Don't add to processed set so it can be retried
                # (optional: add retry limit)

    except Exception as e:
        print(f"❌ Error polling GitHub: {str(e)}")

    return processed_issues


def main():
    """Main cron trigger loop."""
    print("🤖 ADW Cron Trigger Started")
    print(f"Polling interval: {POLL_INTERVAL_SECONDS} seconds")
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
    print("📡 Starting polling loop...\n")

    # Track processed issues to avoid duplicates
    processed_issues: Set[int] = set()

    try:
        while True:
            try:
                processed_issues = poll_and_process(processed_issues)
            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"❌ Polling error: {str(e)}")

            # Wait before next poll
            time.sleep(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\n\n⏹️  Cron trigger stopped by user")
        sys.exit(0)


if __name__ == "__main__":
    main()
