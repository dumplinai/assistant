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
repo_name = "your-repo-name"  # Change this
repo_description = "Description of your repository"  # Optional

print("Initializing git repository...")
subprocess.run(["git", "init"], check=True)

print("Adding all files...")
subprocess.run(["git", "add", "."], check=True)

print("Creating initial commit...")
subprocess.run(["git", "commit", "-m", "Initial commit"], check=True)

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
    print("\nSuccessfully pushed to GitHub!")