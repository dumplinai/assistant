# Telegram LangChain Assistant

A modular Telegram bot built with LangChain that provides reasoning capabilities and memory using the ReAct pattern.

## Features

- **Modular LLM Provider**: Easy to switch between OpenAI, Anthropic, and other providers
- **ReAct Reasoning**: Agent can think through problems step-by-step
- **Per-user Memory**: Each Telegram user gets isolated conversation history
- **Tool-ready**: Framework supports adding custom tools
- **LangSmith Integration**: Built-in tracing and monitoring for conversation flows

## Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your actual API keys and bot token.

3. **Optional - Setup LangSmith** (for tracing and monitoring):
   - Get your API key from [LangSmith](https://smith.langchain.com/)
   - Add `LANGSMITH_API_KEY=your_key_here` to your `.env` file
   - Tracing is enabled by default with project name "telegram-assistant"

4. **Get a Telegram Bot Token**:
   - Message [@BotFather](https://t.me/botfather) on Telegram
   - Create a new bot with `/newbot`
   - Copy the token to your `.env` file

5. **Run the bot**:
   ```bash
   python main.py
   ```

## Usage

- Start a conversation with `/start`
- Send messages to the bot - it will reason through responses
- The bot maintains memory of your conversation

## Configuration

Edit `.env` to change:
- `LLM_PROVIDER`: Switch between `openai`, `anthropic`, etc.
- `LLM_MODEL`: Change the specific model (e.g., `gpt-4o-mini`, `claude-3-sonnet`)
- `LANGSMITH_API_KEY`: Your LangSmith API key (tracing enabled by default)

## Architecture

- `config.py`: Environment variable management
- `llm_provider.py`: Modular LLM interface
- `memory.py`: In-memory conversation storage
- `agent.py`: ReAct agent with LangChain
- `telegram_bot.py`: Telegram bot handlers
- `main.py`: Application entry point
