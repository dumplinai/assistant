# ADW System - Quick Start Guide

The ADW (Autonomous Development Workflow) system has been successfully implemented in this repository!

## What Was Implemented

### Core System Files
- `adws/adw_plan_build.py` - Main workflow orchestrator
- `adws/agent.py` - Claude Code CLI interface
- `adws/github.py` - GitHub operations
- `adws/data_types.py` - Type definitions
- `adws/utils.py` - Utility functions
- `adws/trigger_cron.py` - Polling trigger
- `adws/trigger_webhook.py` - Webhook trigger

### Slash Commands (Already Existed)
All 7 required slash commands are in `.claude/commands/`:
- ✅ classify_issue.md
- ✅ chore.md
- ✅ bug.md
- ✅ feature.md
- ✅ find_plan_file.md
- ✅ generate_branch_name.md
- ✅ implement.md
- ✅ commit.md
- ✅ pull_request.md

### Environment Setup
- ✅ `.env` file exists in parent directory with:
  - ANTHROPIC_API_KEY
  - GITHUB_PAT
- ✅ `.gitignore` configured
- ✅ `pyproject.toml` for dependencies
- ✅ Directory structure created (agents/, specs/)

## Quick Test

### 1. Verify Dependencies

```bash
# Check Claude Code is installed
claude --version

# Check GitHub CLI
gh auth status

# Should show you're authenticated to github.com/dumplinai
```

### 2. Test Manual Workflow

```bash
# Navigate to adws directory
cd adws

# Run workflow on a test issue (replace 1 with actual issue number)
uv run python -m adws.adw_plan_build 1
```

This will:
1. Fetch issue #1
2. Classify it as /chore, /bug, or /feature
3. Generate an implementation plan in `specs/`
4. Create a feature branch
5. Implement the plan
6. Create commits
7. Open a pull request

### 3. Monitor Execution

Watch the logs in real-time:
```bash
# In another terminal
tail -f ../agents/*/adw_plan_build/execution.log
```

## Next Steps

### Option A: Manual Execution
Run the workflow manually whenever you want to process an issue:
```bash
cd adws
uv run python -m adws.adw_plan_build <issue_number>
```

### Option B: Automated Polling
Start the cron trigger to automatically process issues with "adw" keyword:
```bash
cd adws
uv run python -m adws.trigger_cron
```

Leave it running. It will check GitHub every 20 seconds for:
- Issues with "adw" label
- Issues with "adw" in comments
- Issues with "adw" in description

### Option C: Webhook Server
For production use, run the webhook server:
```bash
cd adws
uv run python -m adws.trigger_webhook
```

Then configure GitHub webhooks (see IMPLEMENTATION.md for details).

## Triggering ADW

To trigger the ADW workflow on an issue, you can:

1. **Add a label**: Label the issue with "adw"
2. **Comment**: Add a comment with "adw" anywhere in the text
3. **Issue body**: Include "adw" in the issue description

## Project Structure

```
assistant/
├── .env                      # Environment variables (in parent dir)
├── .gitignore               # Git ignore rules
├── .claude/commands/        # Slash commands (already existed)
├── adws/                    # ADW system (newly created)
│   ├── adw_plan_build.py   # Main workflow
│   ├── agent.py            # Claude interface
│   ├── github.py           # GitHub ops
│   ├── data_types.py       # Models
│   ├── utils.py            # Utilities
│   ├── trigger_cron.py     # Polling trigger
│   ├── trigger_webhook.py  # Webhook server
│   ├── pyproject.toml      # Dependencies
│   └── README.md           # Full documentation
├── agents/                  # Runtime agent data
│   └── {adw_id}/           # Created per workflow
├── specs/                   # Implementation plans
│   └── *.md                # Created by planner
└── QUICKSTART.md           # This file
```

## Troubleshooting

### Import Errors
If you get import errors, make sure you're using `uv run`:
```bash
uv run python -m adws.adw_plan_build 1
```

Not just:
```bash
python -m adws.adw_plan_build 1
```

### GitHub Authentication
The system uses the `GITHUB_PAT` from `../.env`. Verify it's set:
```bash
cat ../.env | grep GITHUB_PAT
```

### Claude Code Path
If Claude Code is not in your PATH, set it in `../.env`:
```bash
echo 'CLAUDE_CODE_PATH=/full/path/to/claude' >> ../.env
```

## What Happens During a Workflow?

1. **Classify** (~5-10s): Determines if issue is chore/bug/feature
2. **Plan** (~30-60s): Creates detailed implementation plan
3. **Commit Plan** (~2s): Commits plan to main branch
4. **Branch** (~3s): Creates feature branch (e.g., `feat-42-abc12345-add-auth`)
5. **Implement** (~60-300s): Executes the plan, modifies code
6. **Commit** (~2s): Commits implementation
7. **PR** (~5s): Creates pull request

**Total time**: 2-6 minutes per issue

## Cost Estimate

Per workflow (approximate):
- Classifier: $0.01-0.05
- Planner: $0.10-0.50
- Implementor: $0.50-2.00
- **Total**: ~$0.60-2.50

Monitor costs at: https://console.anthropic.com

## Documentation

For complete documentation, see:
- `adws/README.md` - Full ADW system documentation
- `IMPLEMENTATION.md` - Original implementation guide

## Support

For issues, check:
1. adws/README.md - Full documentation
2. Logs at `agents/*/adw_plan_build/execution.log`
3. GitHub issues for this repository

Happy automating! 🤖
