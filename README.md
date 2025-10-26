# Emily Bot 🤖

Emily is an AI assistant that can query MongoDB databases through Telegram using natural language.

## 🏗️ Project Structure

```
assistant/
├── core/                    # Core Emily Bot modules
│   ├── __init__.py
│   ├── agent.py            # Main AI agent logic
│   ├── config.py           # Configuration management
│   ├── llm_provider.py     # LLM provider setup
│   ├── main.py             # Main application entry point
│   ├── memory.py           # Conversation memory
│   └── telegram_bot.py     # Telegram bot handlers
├── tools/                  # Tools and integrations
│   ├── __init__.py
│   ├── mongodb_agent.py    # MongoDB query agent
│   └── mongodb_tool.py     # MongoDB tool wrapper
├── scripts/                # Utility scripts
│   ├── run_background.py   # Background runner
│   ├── emily_service.py    # Windows service
│   ├── test_service.py     # Service tester
│   ├── run_emily.py        # Interactive runner
│   └── *.bat, *.ps1        # Management scripts
├── docs/                   # Documentation
│   ├── README.md
│   └── BACKGROUND_SETUP.md
├── logs/                   # Log files
│   └── emily_background.log
├── main.py                 # Main entry point
└── requirements.txt        # Dependencies
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file with:
```env
TELEGRAM_BOT_TOKEN=your_bot_token
ANTHROPIC_API_KEY=your_anthropic_key
MONGO_URI=your_mongodb_uri
MONGO_DB=your_database_name
```

### 3. Run Emily
```bash
# Interactive mode
python main.py

# Background mode
python scripts/run_background.py

# Or use the batch file
scripts/start_emily_background.bat
```

## 🛠️ Features

- **Natural Language Queries**: Ask Emily questions about your MongoDB database
- **Telegram Integration**: Chat with Emily through Telegram
- **Auto-Restart**: Automatically restarts if it crashes
- **Background Running**: Runs 24/7 in the background
- **Comprehensive Logging**: All activity is logged
- **Memory**: Remembers conversation context

## 📱 Usage

Once running, message Emily on Telegram:

- "How many creators are in the database?"
- "What are the top 5 creators by follower count?"
- "Show me posts about sushi restaurants"
- "What collections are available?"

## 🔧 Management

### Background Process
```bash
# Start
python scripts/run_background.py

# Check logs
Get-Content logs/emily_background.log -Tail 20

# Stop (find PID in Task Manager)
taskkill /PID <PID_NUMBER> /F
```

### Windows Service (Admin Required)
```bash
# Install service
powershell -ExecutionPolicy Bypass -File scripts/install_service.ps1

# Manage service
scripts/manage_service.bat
```

## 📊 Database Schema

Emily can query these MongoDB collections:
- **creators**: Social media content creators
- **posts**: Social media posts
- **engagement**: Post engagement metrics
- **places**: Restaurant/location data
- **restaurantsFromPosts**: Extracted restaurants
- **city_boundaries**: Geographic boundaries

## 🐛 Troubleshooting

1. **Bot not responding**: Check `logs/emily_background.log`
2. **Import errors**: Ensure you're in the project root directory
3. **Service issues**: Run PowerShell as Administrator
4. **Database connection**: Verify MongoDB URI and credentials

## 📝 Development

### Adding New Tools
1. Create tool in `tools/` directory
2. Import in `core/main.py`
3. Add to assistant in `setup_database_tool()`

### Testing
```bash
# Test core functionality
python scripts/test_service.py

# Test interactive mode
python scripts/run_emily.py
```

## 📄 License

This project is for personal use. Emily is your AI assistant! 🤖✨
