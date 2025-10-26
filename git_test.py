#!/usr/bin/env -S uv run
# /// script
# dependencies = ["python-dotenv"]
# ///

import os
import subprocess
from dotenv import load_dotenv

# Load .env from parent directory
load_dotenv("../.env")
load_dotenv(".env")  # Also check current directory

# Get the token
token = os.getenv("GITHUB_PAT")

if not token:
    print("Error: GITHUB_PAT not found in environment")
    exit(1)

# Set environment for subprocess
env = os.environ.copy()
env["GH_TOKEN"] = token
env["GITHUB_TOKEN"] = token

# Repository name to create
old_repo_name = "your-repo-name"  # The old one to delete
repo_name = "assistant"  # Your new repository name
repo_description = "AI Assistant project"  # Optional

# Step 1: Delete the old repository if it exists
print(f"Attempting to delete old repository {old_repo_name}...")
delete_result = subprocess.run(
    ["gh", "repo", "delete", old_repo_name, "--yes"],
    env=env,
    capture_output=True,
    text=True
)
if delete_result.returncode == 0:
    print(f"Successfully deleted {old_repo_name}")
else:
    print(f"Could not delete {old_repo_name} (may not exist)")
    if delete_result.stderr:
        print(delete_result.stderr)

# Step 2: Initialize git repository if not already
if not os.path.exists(".git"):
    print("Initializing git repository...")
    subprocess.run(["git", "init"], check=True)

print("Adding all files...")
subprocess.run(["git", "add", "."], check=True)

print("Creating initial commit...")
try:
    subprocess.run(["git", "commit", "-m", "Initial commit"], check=True)
except subprocess.CalledProcessError:
    print("Commit failed (may already be committed, continuing...)")

print(f"Creating GitHub repository {repo_name}...")
result = subprocess.run(
    ["gh", "repo", "create", repo_name, "--public", "--description", repo_description, "--source", "."],
    env=env,
    capture_output=True,
    text=True
)

print("STDOUT:")
print(result.stdout)
if result.stderr:
    print("\nSTDERR:")
    print(result.stderr)

if result.returncode == 0:
    print(f"\nSuccessfully created and pushed to {repo_name}!")
    print(f"Repository URL: https://github.com/YOUR_USERNAME/{repo_name}")