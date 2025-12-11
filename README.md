# 🎙️ Advanced LiveKit Voice AI Assistant

A fully-featured voice AI assistant powered by LiveKit that goes beyond basic conversations. Control your system, search the web, manage your calendar, read emails, and more—all through natural voice commands.

## ✨ Features

This isn't just a chatbot—it's a complete voice-controlled AI assistant with real-world capabilities:

### 🎤 **Natural Voice Conversations**
- Low-latency real-time voice interaction
- Intelligent interruption handling
- Natural conversation flow with advanced turn detection

### 💻 **System Control**
- Launch applications (Browser, VS Code, File Explorer, custom apps)
- Execute terminal commands with safety confirmations
- Create and delete files and folders
- Full Windows system integration

### 🌐 **Web Search**
- Real-time web search using DuckDuckGo
- Get current information, news, and facts
- Answer questions about current events

### 🐙 **GitHub Integration**
- List your repositories
- Create and manage issues
- Read file contents from any repository
- Full GitHub API integration

### 📅 **Google Calendar**
- Add events with natural language
- Set custom durations and descriptions
- OAuth2 authentication for secure access

### 📧 **Gmail Integration**
- Read recent emails
- Search emails by sender, subject, or status
- Get email summaries on demand

### 🧠 **Persistent Memory**
- Save important information across sessions
- Remember user preferences and details
- Retrieve stored memories on demand
- Forget specific information when needed

### ⏰ **Utilities**
- Get current date and time
- More tools can be easily added

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or later
- API Keys (see Environment Variables section)
- Google Cloud credentials for Calendar/Gmail (optional)

### 1. Install Dependencies

```bash
# Install dependencies using UV
uv sync
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

**Required variables:**
```env
OPENAI_API_KEY=your_openai_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
```

**Optional for enhanced features:**
```env
GITHUB_TOKEN=your_github_token
LIVEKIT_URL=your_livekit_url
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
LLM_CHOICE=gpt-4.1-mini
```

### 3. Google OAuth Setup (Optional - for Calendar/Gmail)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google Calendar API and Gmail API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download the credentials and save as `credentials.json` in the project root
6. On first run, you'll be prompted to authenticate in your browser

### 4. Download Required Model Files

```bash
uv run python livekit_mcp_agent.py download-files
```

### 5. Run the Agent

```bash
# Console mode (test locally with your microphone)
uv run python livekit_mcp_agent.py console

# Development mode (connect to LiveKit server)
uv run python livekit_mcp_agent.py dev

# Production mode
uv run python livekit_mcp_agent.py start
```

## 🎯 Usage Examples

Once running, you can interact with your assistant using natural voice commands:

**System Control:**
- "Open VS Code"
- "Launch my browser and go to GitHub"
- "Create a folder called 'projects' on my desktop"
- "Run the command 'git status'"

**Web Search:**
- "Search for the latest news about AI"
- "What's the weather like today?"
- "Find information about Python async programming"

**GitHub:**
- "List my recent repositories"
- "Create an issue in my project called 'Fix login bug'"
- "Show me the README file from my repository"

**Calendar:**
- "Add a meeting tomorrow at 2 PM for 1 hour"
- "Schedule a dentist appointment next Monday at 10 AM"

**Gmail:**
- "Read my recent emails"
- "Show me unread emails from my boss"
- "What emails did I get about the project?"

**Memory:**
- "Remember that my favorite color is blue"
- "What's my favorite color?"
- "List everything you remember about me"
- "Forget my favorite color"

**Utilities:**
- "What time is it?"
- "What's today's date?"

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   LiveKit   │────▶│  Voice Pipeline  │────▶│  Function Tools │
│   Client    │     │                  │     │                 │
└─────────────┘     └──────────────────┘     └─────────────────┘
                            │                         │
                     ┌──────┴──────┐         ┌────────┴────────┐
                     │             │         │                 │
               ┌─────▼────┐  ┌────▼─────┐  ▼                 ▼
               │ OpenAI   │  │ Cartesia │  System      Google APIs
               │   STT    │  │   TTS    │  Control     Calendar/Gmail
               └──────────┘  └──────────┘  GitHub      DuckDuckGo
                                           Memory
```

## 🛠️ Voice Pipeline Configuration

The agent uses a modular voice pipeline with swappable components:

### Speech-to-Text (STT)
- **Current**: OpenAI Whisper
- Alternatives: Deepgram Nova-2, AssemblyAI, Azure Speech

### Large Language Model (LLM)
- **Current**: OpenAI GPT-4.1-mini (configurable)
- Alternatives: Anthropic Claude, Google Gemini, Groq

### Text-to-Speech (TTS)
- **Current**: Cartesia (ultra-low latency)
- Alternatives: OpenAI Echo, ElevenLabs

### Voice Activity Detection (VAD)
- **Current**: Silero VAD (reliable voice detection)

## 📁 Project Structure

```
livekit-agent/
├── livekit_mcp_agent.py     # Main agent implementation
├── pyproject.toml            # Dependencies
├── .env.example              # Environment template
├── .env                      # Your credentials (not committed)
├── credentials.json          # Google OAuth (not committed)
├── token.json                # Google tokens (not committed)
├── memory.json               # Persistent memory (not committed)
└── README.md
```

## 🔒 Security Best Practices

**Important:** The following files contain sensitive credentials and should **NEVER** be committed to version control:

- `.env` - API keys and secrets
- `credentials.json` - Google OAuth credentials
- `token.json` - Google OAuth tokens
- `memory.json` - User data and preferences

These files are already listed in `.gitignore` to protect your credentials.

## 🌐 Deploy to LiveKit Cloud

### 1. Create a LiveKit Cloud Account

Sign up at [LiveKit Cloud](https://cloud.livekit.io/)

### 2. Install the LiveKit CLI

**Windows:**
```bash
winget install LiveKit.LiveKitCLI
```

**Mac:**
```bash
brew install livekit
```

**Linux:**
```bash
curl -sSL https://get.livekit.io/ | bash
```

### 3. Authenticate with LiveKit Cloud

```bash
lk cloud auth
```

### 4. Configure Environment Variables

```bash
lk app env -w
```

This will write your LiveKit credentials to `.env.local`

### 5. Start Your Agent

```bash
uv run python livekit_mcp_agent.py start
```

### 6. Create an Agent in LiveKit Cloud

```bash
lk agent create
```

### 7. Test in the Playground

Visit the [LiveKit Agents Playground](https://agents-playground.livekit.io/) to test your agent.

## 🔧 Customization

### Adding Custom Tools

You can easily add new capabilities using the `@function_tool` decorator:

```python
from livekit.agents import function_tool, RunContext

class Assistant(Agent):
    @function_tool
    async def custom_tool(self, context: RunContext, param: str) -> str:
        """Description of what this tool does."""
        # Your implementation here
        return f"Result: {param}"
```

### Modifying Agent Behavior

Edit the agent's instructions in `livekit_mcp_agent.py`:

```python
class Assistant(Agent):
    def __init__(self):
        super().__init__(
            instructions="""Your custom instructions here..."""
        )
```

## 📊 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | OpenAI API key for LLM/STT |
| `DEEPGRAM_API_KEY` | No | Deepgram API key for STT (alternative) |
| `GITHUB_TOKEN` | No | GitHub personal access token |
| `LIVEKIT_URL` | No | LiveKit server URL (for deployment) |
| `LIVEKIT_API_KEY` | No | LiveKit API key (for deployment) |
| `LIVEKIT_API_SECRET` | No | LiveKit API secret (for deployment) |
| `LLM_CHOICE` | No | Model selection (default: gpt-4.1-mini) |
| `LOG_LEVEL` | No | Logging level (default: INFO) |

## 🐛 Troubleshooting

### Google OAuth Issues
- Ensure `credentials.json` is in the project root
- Check that Calendar and Gmail APIs are enabled in Google Cloud Console
- Delete `token.json` and re-authenticate if you get auth errors

### API Key Issues
- Verify all required API keys are set in `.env`
- Check that API keys are valid and have sufficient credits
- Ensure no extra whitespace in environment variable values

### Audio Issues in Console Mode
- Check microphone/speaker permissions
- Verify audio devices are correctly configured
- Try adjusting VAD sensitivity if voice detection is problematic

### GitHub Integration Issues
- Ensure `GITHUB_TOKEN` is set in `.env`
- Verify the token has appropriate permissions (repo, issues)
- Use a personal access token, not OAuth app token

## 📚 Resources

- [LiveKit Agents Documentation](https://docs.livekit.io/agents/)
- [LiveKit Python SDK](https://github.com/livekit/agents)
- [Google Calendar API](https://developers.google.com/calendar)
- [Gmail API](https://developers.google.com/gmail)
- [GitHub API](https://docs.github.com/en/rest)

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Contributions are welcome! Feel free to submit issues or pull requests.

---

**Built with ❤️ using LiveKit Agents**
