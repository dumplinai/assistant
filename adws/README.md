# ADW (Autonomous Development Workflow) System

An autonomous development workflow system that uses Claude Code CLI to automate the entire software development lifecycle - from issue classification to pull request creation.

## Overview

ADW monitors GitHub issues, classifies them, generates implementation plans, creates branches, implements changes, commits code, and opens pull requests - all automatically.

## Architecture

```
┌─────────────────┐
│  GitHub Issues  │
│   + Comments    │
└────────┬────────┘
         │
         ├─ Cron Polling ──┐
         │                  │
         └─ Webhook  ───────┤
                            │
                    ┌───────▼────────┐
                    │  ADW Workflow   │
                    └───────┬────────┘
                            │
         ┌──────────────────┼──────────────────┐
         │                  │                  │
    ┌────▼─────┐     ┌─────▼──────┐    ┌─────▼──────┐
    │Classifier│     │  Planner   │    │Implementor │
    │  Agent   │────▶│   Agent    │───▶│   Agent    │
    └──────────┘     └────────────┘    └─────┬──────┘
                                              │
                                        ┌─────▼─────┐
                                        │    PR     │
                                        │  Created  │
                                        └───────────┘
```

## Components

### Core Modules

- **adw_plan_build.py**: Main workflow orchestrator
- **agent.py**: Claude Code CLI interface
- **github.py**: GitHub operations (issues, comments, PRs)
- **data_types.py**: Pydantic models for type safety
- **utils.py**: Utility functions
- **trigger_cron.py**: Polling-based trigger
- **trigger_webhook.py**: Webhook-based trigger

### Agents

1. **Classifier**: Categorizes issues as /chore, /bug, or /feature
2. **Planner**: Generates detailed implementation plans
3. **Branch Creator**: Creates feature branches
4. **Implementor**: Executes the implementation plan
5. **Committer**: Creates git commits
6. **PR Creator**: Opens pull requests

## Installation

### Prerequisites

```bash
# 1. Install Claude Code CLI
# Follow instructions at https://docs.anthropic.com/claude-code

# 2. Install GitHub CLI
# Windows:
winget install GitHub.cli

# macOS:
brew install gh

# Linux:
sudo apt install gh

# 3. Install uv (Python package manager)
# Windows:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS/Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Setup

1. **Configure environment variables** (in parent directory):

```bash
# Create ../.env file
cd ..
cat > .env << EOF
ANTHROPIC_API_KEY=sk-ant-your-key-here
GITHUB_PAT=ghp-your-github-token-here
EOF
```

Generate GitHub token at: https://github.com/settings/tokens/new
Required scopes: `repo`

2. **Install dependencies**:

```bash
cd adws
uv sync
```

3. **Verify installation**:

```bash
# Check Claude Code
claude --version

# Check GitHub CLI
gh auth status

# Check dependencies
uv run python -c "import adws; print('✓ ADW system ready')"
```

## Usage

### Manual Execution

Process a specific issue:

```bash
cd adws
uv run python -m adws.adw_plan_build <issue_number>
```

Example:
```bash
uv run python -m adws.adw_plan_build 42
```

### Automated Triggers

#### Option 1: Cron Polling

Continuously polls GitHub for issues with "adw" keyword:

```bash
cd adws
uv run python -m adws.trigger_cron
```

Polls every 20 seconds by default.

#### Option 2: Webhook Server

Responds to GitHub webhook events in real-time:

```bash
cd adws
uv run python -m adws.trigger_webhook
```

Server runs on port 8001 by default.

**GitHub Webhook Configuration:**
1. Go to repository Settings → Webhooks → Add webhook
2. Payload URL: `http://your-server:8001/gh-webhook`
3. Content type: `application/json`
4. Events: Issues, Issue comments
5. Active: ✓

## Workflow

### Trigger Methods

1. **Label**: Add "adw" label to an issue
2. **Comment**: Comment "adw" on an issue
3. **Issue Body**: Include "adw" in the issue description

### Workflow Steps

1. **Classification** (5-10s)
   - Analyzes issue content
   - Returns: `/chore`, `/bug`, or `/feature`

2. **Planning** (30-60s)
   - Researches codebase
   - Generates detailed plan in `specs/`
   - Commits plan to main branch

3. **Branch Creation** (2-5s)
   - Creates branch: `{type}-{number}-{adw_id}-{slug}`
   - Example: `feat-42-a1b2c3d4-add-user-auth`

4. **Implementation** (60-300s)
   - Reads plan file
   - Analyzes codebase
   - Implements all changes
   - Runs tests

5. **Commit** (2-5s)
   - Stages all changes
   - Creates descriptive commit message
   - Format: `{type}: {description} for #{number}`

6. **Pull Request** (5-10s)
   - Pushes branch to GitHub
   - Creates PR with summary
   - Links to original issue
   - Closes #{number}

Total time: ~2-6 minutes per issue

## Configuration

### Environment Variables

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-...     # Claude API key
GITHUB_PAT=ghp-...                # GitHub Personal Access Token

# Optional
CLAUDE_CODE_PATH=claude           # Path to Claude CLI
PORT=8001                         # Webhook server port
```

### Customization

#### Change Models

Edit `adw_plan_build.py`:

```python
request = AgentTemplateRequest(
    agent_name=AGENT_IMPLEMENTOR,
    slash_command="/implement",
    args=[plan_file_path],
    adw_id=adw_id,
    model="opus"  # Change from "sonnet"
)
```

#### Modify Workflow

Edit the `main()` function in `adw_plan_build.py` to:
- Reorder steps
- Add validation gates
- Skip certain steps conditionally
- Add custom agents

## Directory Structure

```
assistant/                    # Project root
├── .env                     # Environment variables
├── .gitignore              # Git ignore rules
├── .claude/
│   └── commands/           # Slash commands
│       ├── classify_issue.md
│       ├── chore.md
│       ├── bug.md
│       ├── feature.md
│       ├── find_plan_file.md
│       ├── generate_branch_name.md
│       ├── implement.md
│       ├── commit.md
│       └── pull_request.md
├── adws/                   # ADW system
│   ├── __init__.py
│   ├── adw_plan_build.py
│   ├── agent.py
│   ├── github.py
│   ├── data_types.py
│   ├── utils.py
│   ├── trigger_cron.py
│   ├── trigger_webhook.py
│   ├── pyproject.toml
│   └── README.md
├── agents/                 # Created at runtime
│   └── {adw_id}/
│       ├── adw_plan_build/
│       │   └── execution.log
│       └── {agent_name}/
│           └── raw_output.txt
└── specs/                  # Implementation plans
    └── {feature}-plan.md
```

## Monitoring

### View Logs

```bash
# Watch workflow execution
tail -f ../agents/*/adw_plan_build/execution.log

# Count successful workflows
grep "✅ ADW workflow completed" ../agents/*/adw_plan_build/execution.log | wc -l

# Find failures
grep "❌" ../agents/*/adw_plan_build/execution.log
```

### Agent Outputs

Each agent's output is saved:
```bash
cat ../agents/{adw_id}/{agent_name}/raw_output.txt
```

## Troubleshooting

### Common Issues

**"ANTHROPIC_API_KEY not set"**
```bash
# Check if .env exists in parent directory
ls -la ../.env

# Verify contents
cat ../.env | grep ANTHROPIC_API_KEY
```

**"GITHUB_PAT not set"**
```bash
# Generate token
gh auth token

# Add to .env
echo "GITHUB_PAT=$(gh auth token)" >> ../.env
```

**"Claude Code CLI not found"**
```bash
# Check installation
which claude

# If not in PATH, set explicitly
echo "CLAUDE_CODE_PATH=/full/path/to/claude" >> ../.env
```

**"Invalid command selected: /xyz"**
- Classifier agent failed
- Check `.claude/commands/classify_issue.md`
- Test: `claude -p "/classify_issue $(gh issue view 1 --json number,title,body)"`

**"No plan file found"**
- Planner agent didn't create file
- Check `.claude/commands/{chore,bug,feature}.md`
- Verify `specs/` directory exists

## Security

- **Never commit `.env`** (included in `.gitignore`)
- **Rotate API keys** regularly
- **Use fine-grained GitHub tokens** with minimal permissions
- **Enable branch protection** on main/master
- **Require PR reviews** before merging ADW-generated PRs
- **Monitor API costs** via Anthropic dashboard

## Performance

- Average workflow: 2-6 minutes
- Classifier: ~5-10s
- Planner: ~30-60s (sonnet) / ~15-30s (haiku)
- Implementor: ~60-300s (depends on complexity)

## Cost Estimation

Approximate costs per workflow (as of 2025):
- Classifier (sonnet): $0.01-0.05
- Planner (sonnet): $0.10-0.50
- Implementor (sonnet): $0.50-2.00
- Total: ~$0.60-2.50 per issue

Use haiku for cost-sensitive operations.

## Development

### Running Tests

```bash
uv run pytest
```

### Code Style

```bash
uv run black adws/
uv run ruff check adws/
```

## License

MIT

## Support

For issues and feature requests, visit: https://github.com/dumplinai/assistant/issues
