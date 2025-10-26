# ADW Implementation Guide

## Prerequisites

### Required Tools
```bash
# 1. GitHub CLI
brew install gh              # macOS
# sudo apt install gh        # Ubuntu/Debian
# winget install GitHub.cli  # Windows
gh auth login

# 2. Claude Code CLI
# Install from: https://docs.anthropic.com/en/docs/claude-code

# 3. Python package manager
curl -LsSf https://astral.sh/uv/install.sh | sh  # macOS/Linux
# powershell -c "irm https://astral.sh/uv/install.ps1 | iex"  # Windows
```

### Required Environment Variables
```bash
# .env file in adws/ directory
ANTHROPIC_API_KEY="sk-ant-..."
GITHUB_PAT="ghp_..."             # GitHub Personal Access Token (required)

# Optional (defaults shown)
CLAUDE_CODE_PATH="claude"        # Path to Claude CLI if not in PATH
```

**Note**: This implementation **requires** `GITHUB_PAT` to be set in `.env`. While the system technically supports using `gh auth login` alone, for consistency and reliability across all environments (especially webhooks and cron jobs), you should always set `GITHUB_PAT`.

### Required Claude Code Slash Commands

You **must** have these slash commands in `.claude/commands/` at your **project root** (parent of `adws/`):

#### 1. `/classify_issue.md`
**Purpose**: Analyze GitHub issue and return issue type

**Input**: JSON string of `GitHubIssue` model
**Output**: Exactly one of: `/chore` | `/bug` | `/feature`
**Example**:
```
Analyze this issue and respond with ONLY the slash command (/chore, /bug, or /feature).
No explanation, just the command.

Issue: {{ARG_1}}

Rules:
- /chore: Documentation, refactoring, maintenance, dependencies
- /bug: Fixes for broken functionality
- /feature: New functionality or enhancements
```

#### 2. `/chore.md`, `/bug.md`, `/feature.md`
**Purpose**: Generate implementation plan for classified issue

**Input**: Issue title + body as single string
**Output**: Creates `specs/{slug}-plan.md` file and describes what was created
**Example** (`/feature.md`):
```
Create an implementation plan for this feature request:

{{ARG_1}}

Generate a detailed plan file in the specs/ directory with:
1. Requirements analysis
2. Technical approach
3. Step-by-step implementation tasks
4. Files to create/modify
5. Testing strategy

Save as: specs/{kebab-case-title}-plan.md

After creating the file, output a summary describing what you created.
```

#### 3. `/find_plan_file.md`
**Purpose**: Extract plan file path from planner agent output

**Input**: Raw text output from planner agent
**Output**: Just the file path (e.g., `specs/add-auth-plan.md`)
**Example**:
```
Extract the plan file path from this agent output:

{{ARG_1}}

Return ONLY the file path (e.g., specs/feature-name-plan.md).
If no file path found, return: 0
```

#### 4. `/generate_branch_name.md`
**Purpose**: Create and checkout git branch

**Input**:
- `ARG_1`: Issue type (chore|bug|feature - no slash)
- `ARG_2`: ADW ID (8-char UUID)
- `ARG_3`: Issue JSON

**Output**: Branch name that was created
**Example**:
```
Create a git branch for this issue:
- Type: {{ARG_1}}
- ADW ID: {{ARG_2}}
- Issue: {{ARG_3}}

Format: {type}-{issue_number}-{adw_id}-{slug}
Example: feat-456-a1b2c3d4-add-user-authentication

Steps:
1. Parse issue number and title from JSON
2. Create kebab-case slug from title (max 50 chars)
3. Run: git checkout -b {branch_name}
4. Output ONLY the branch name
```

#### 5. `/implement.md`
**Purpose**: Execute implementation plan

**Input**: Path to plan file
**Output**: Summary of implementation
**Example**:
```
Implement the plan in this file:

{{ARG_1}}

Steps:
1. Read the plan file
2. Analyze the codebase
3. Implement all changes as specified
4. Run tests and ensure they pass
5. Output a summary of what was implemented
```

#### 6. `/commit.md`
**Purpose**: Create git commit with proper message format

**Input**:
- `ARG_1`: Agent name (e.g., sdlc_planner, sdlc_implementor)
- `ARG_2`: Issue type (chore|bug|feature - no slash)
- `ARG_3`: Issue JSON

**Output**: The commit message that was used
**Example**:
```
Create a git commit for:
- Agent: {{ARG_1}}
- Type: {{ARG_2}}
- Issue: {{ARG_3}}

Message format:
{type}: {brief description} for #{issue_number}

Generated with ADW
🤖 Generated with [Claude Code](https://claude.ai/code)

Steps:
1. Stage all changes: git add .
2. Create commit with formatted message
3. Output the commit message
```

#### 7. `/pull_request.md`
**Purpose**: Create GitHub pull request

**Input**:
- `ARG_1`: Branch name
- `ARG_2`: Issue JSON
- `ARG_3`: Plan file path
- `ARG_4`: ADW ID

**Output**: Pull request URL
**Example**:
```
Create a pull request:
- Branch: {{ARG_1}}
- Issue: {{ARG_2}}
- Plan: {{ARG_3}}
- ADW ID: {{ARG_4}}

Steps:
1. Push branch: git push -u origin {{ARG_1}}
2. Read plan file for summary
3. Create PR with gh CLI:
   - Title: [#{number}] {issue title}
   - Body: Summary from plan + "Closes #{number}" + "ADW ID: {{ARG_4}}"
4. Output the PR URL
```

## Project Structure

```
your-project/
├── .claude/
│   └── commands/              # Slash commands (see above)
│       ├── classify_issue.md
│       ├── chore.md
│       ├── bug.md
│       ├── feature.md
│       ├── find_plan_file.md
│       ├── generate_branch_name.md
│       ├── implement.md
│       ├── commit.md
│       └── pull_request.md
├── adws/                      # ADW system (this codebase)
│   ├── adw_plan_build.py     # Main workflow
│   ├── trigger_cron.py       # Polling trigger
│   ├── trigger_webhook.py    # Webhook trigger
│   ├── agent.py              # Claude Code interface
│   ├── github.py             # GitHub operations
│   ├── data_types.py         # Pydantic models
│   ├── utils.py              # Utilities
│   └── .env                  # Environment variables
├── agents/                    # Created at runtime
│   └── {adw_id}/
│       ├── adw_plan_build/
│       │   └── execution.log
│       └── {agent_name}/
│           ├── prompts/
│           ├── raw_output.jsonl
│           └── raw_output.json
└── specs/                     # Created by planner agents
    └── {feature}-plan.md
```

## Implementation Steps

### 1. Setup Environment

```bash
# Clone/copy adws/ directory into your project
cd your-project
git clone <adws-repo> adws  # Or copy files

# Create .env file
cd adws
cat > .env << EOF
ANTHROPIC_API_KEY=sk-ant-your-key-here
GITHUB_PAT=ghp-your-github-token-here
EOF

# Generate GitHub token if you don't have one:
# Go to: https://github.com/settings/tokens/new
# Required scopes: repo (or public_repo for public repos only)
# Or use: gh auth token (if you've already done gh auth login)

# Test Claude Code
claude --version

# Test GitHub CLI
gh auth status
```

### 2. Create Slash Commands

Create each command in `.claude/commands/` at **project root** (not in `adws/`):

```bash
cd ..  # Back to project root
mkdir -p .claude/commands

# Create each .md file using templates above
# Make sure each command:
# - Uses correct ARG_N placeholders
# - Outputs expected format
# - Runs git/gh commands as needed
```

**Critical**: Test each slash command independently:
```bash
# Test classify
claude -p "/classify_issue $(gh issue view 1 --json number,title,body)"

# Test feature planning
claude -p "/feature Add user authentication"

# Etc.
```

### 3. Verify Git Setup

```bash
# Ensure you're in a git repository
git remote -v  # Should show github.com origin

# Create specs directory (if not exists)
mkdir -p specs

# Ensure you can push
git push origin main
```

### 4. Run Your First Workflow

```bash
cd adws

# Manual trigger for issue #1
uv run adw_plan_build.py 1

# Watch logs in real-time
tail -f ../agents/*/adw_plan_build/execution.log
```

**Expected output**:
```
ADW ID: a1b2c3d4
issue_command: /feature
Working on branch: feat-1-a1b2c3d4-feature-name
plan_file_path: specs/feature-name-plan.md
Created commit: chore: add implementation plan for #1
Created commit: feature: implement feature for #1
Pull request created: https://github.com/owner/repo/pull/2
```

### 5. Setup Automated Triggers (Optional)

#### Option A: Cron Polling
```bash
# Start monitoring (polls every 20 seconds)
uv run trigger_cron.py

# In another terminal, create an issue or comment "adw"
gh issue create --title "Test issue" --body "Testing ADW"

# Watch it get processed automatically
```

#### Option B: Webhook Server
```bash
# Start webhook server
uv run trigger_webhook.py

# In another terminal, expose to internet (development)
# Using ngrok or similar:
ngrok http 8001

# Configure GitHub webhook:
# Settings → Webhooks → Add webhook
# - URL: https://your-ngrok-url.com/gh-webhook
# - Content type: application/json
# - Events: Issues, Issue comments

# Test by creating an issue
gh issue create --title "Webhook test" --body "Testing"
```

## Troubleshooting

### Issue: "Error: Claude Code CLI is not installed"
```bash
# Check path
which claude
echo $CLAUDE_CODE_PATH

# Update .env if needed
CLAUDE_CODE_PATH=/full/path/to/claude
```

### Issue: "Error classifying issue - Invalid command selected"
```bash
# Your /classify_issue command must return EXACTLY:
# /chore
# /bug
# /feature

# Test it:
claude -p "/classify_issue $(gh issue view 1 --json number,title,body)"
# Should output just the slash command, nothing else
```

### Issue: "Error finding plan file - No plan file found"
```bash
# Check your /feature (or /bug, /chore) command:
# 1. Does it create a file in specs/?
# 2. Does it mention the file path in output?

# Test manually:
claude -p "/feature Add authentication"
ls -la specs/

# Your /find_plan_file should extract that path
```

### Issue: "Error creating branch - Git error"
```bash
# Ensure working directory is clean
git status

# Ensure /generate_branch_name runs git commands
# Test:
claude -p "/generate_branch_name feature abc12345 '{\"number\":1,\"title\":\"Test\"}'"

# Should run: git checkout -b feat-1-abc12345-test
```

### Issue: "Error committing - No changes to commit"
```bash
# Agent didn't make changes
# Check agent output:
cat agents/*/sdlc_implementor/raw_output.json | jq '.[-1].result'

# Ensure /implement actually modifies files
```

### Issue: GitHub authentication failures
```bash
# Ensure GITHUB_PAT is set in .env
cat adws/.env | grep GITHUB_PAT

# Generate token if needed:
gh auth token

# Add to .env:
echo "GITHUB_PAT=$(gh auth token)" >> adws/.env

# Or create manually at: https://github.com/settings/tokens/new
# Required scopes: repo (or public_repo for public repos)
```

## Customization

### Change Models
Edit `adw_plan_build.py` to use different models per agent:

```python
# Line ~124: Classifier
issue_template_request = AgentTemplateRequest(
    agent_name=AGENT_CLASSIFIER,
    slash_command="/classify_issue",
    args=[...],
    adw_id=adw_id,
    model="opus",  # Changed from "sonnet"
)
```

### Add Custom Agents
```python
# In adw_plan_build.py
AGENT_CUSTOM = "my_custom_agent"

# Create request
custom_request = AgentTemplateRequest(
    agent_name=AGENT_CUSTOM,
    slash_command="/my_custom_command",
    args=["arg1", "arg2"],
    adw_id=adw_id,
    model="sonnet"
)

# Execute
custom_response = execute_template(custom_request)

# Output saved to: agents/{adw_id}/my_custom_agent/raw_output.jsonl
```

### Modify Workflow Steps
Edit `main()` function in `adw_plan_build.py`:
- Reorder steps
- Add validation between steps
- Skip certain steps conditionally
- Add approval gates

### Custom Issue Comment Format
Edit `format_issue_message()` in `adw_plan_build.py`:
```python
def format_issue_message(adw_id: str, agent_name: str, message: str, session_id: Optional[str] = None) -> str:
    # Your custom format
    return f"[ADW:{adw_id}] {agent_name} - {message}"
```

## Validation Checklist

Before deploying to production:

- [ ] All 7 slash commands created and tested individually
- [ ] `.env` file has `ANTHROPIC_API_KEY` and `GITHUB_PAT`
- [ ] `GITHUB_PAT` has correct scopes (repo or public_repo)
- [ ] `claude --version` works
- [ ] Manual workflow completes successfully: `uv run adw_plan_build.py <issue_number>`
- [ ] Agents create expected directory structure in `agents/{adw_id}/`
- [ ] Plan files created in `specs/`
- [ ] Git branch created with correct naming
- [ ] Commits created with proper messages
- [ ] Pull request created and linked to issue
- [ ] Issue comments posted with ADW ID tracking
- [ ] Logs written to `agents/{adw_id}/adw_plan_build/execution.log`

## Production Deployment

### Systemd Service (Linux)
```ini
# /etc/systemd/system/adw-cron.service
[Unit]
Description=ADW Cron Trigger
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/project
ExecStart=/home/your-user/.local/bin/uv run /path/to/project/adws/trigger_cron.py
Restart=always
Environment="ANTHROPIC_API_KEY=sk-ant-..."
Environment="GITHUB_PAT=ghp_..."

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable adw-cron
sudo systemctl start adw-cron
sudo systemctl status adw-cron
```

### Docker (Webhook)
```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Install gh CLI
RUN curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg \
    && chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null \
    && apt-get update \
    && apt-get install gh -y

# Install Claude Code (adjust as needed)
# ADD claude /usr/local/bin/claude

# Copy project
COPY . .

# Set environment
ENV ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
ENV GITHUB_PAT=${GITHUB_PAT}
ENV PORT=8001

# Run webhook
CMD ["uv", "run", "adws/trigger_webhook.py"]
```

### Monitoring
```bash
# Check logs
tail -f agents/*/adw_plan_build/execution.log

# Count successful runs
grep "✅ ADW workflow completed" agents/*/adw_plan_build/execution.log | wc -l

# Find failures
grep "❌" agents/*/adw_plan_build/execution.log

# Track costs
grep "total_cost_usd" agents/*/*/raw_output.jsonl | \
  jq -r '.total_cost_usd' | \
  awk '{sum+=$1} END {print "Total: $"sum}'
```

## Security Notes

1. **Never commit `.env`** - Add to `.gitignore`
2. **Rotate API keys** regularly
3. **Use fine-grained GitHub tokens** with minimal permissions:
   - `repo` (or just `public_repo` for public repos)
   - `workflow` if modifying Actions
4. **Enable branch protection** on main/master
5. **Require PR reviews** for ADW-generated PRs
6. **Monitor API costs** (Anthropic dashboard)
7. **Webhook security**: Add signature verification in production

## Next Steps

1. **Test thoroughly** with low-impact issues first
2. **Monitor costs** for your first few runs
3. **Refine slash commands** based on output quality
4. **Add custom validation** in workflow steps
5. **Set up monitoring/alerting** for production
6. **Document your specific slash commands** for your team