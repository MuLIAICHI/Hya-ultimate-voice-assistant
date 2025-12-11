"""
LiveKit Voice Agent
==================
Main agent implementation file. This is a starter template - replace with your actual agent code.
"""

import logging
import os
import shutil
import subprocess
import webbrowser
import json
import base64
from datetime import datetime, timedelta

from dotenv import load_dotenv
from livekit import rtc
from livekit import agents
from livekit.agents import (
    NOT_GIVEN,
    Agent,
    AgentFalseInterruptionEvent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    ModelSettings,
    RoomInputOptions,
    RoomOutputOptions,
    RunContext,
    WorkerOptions,
    cli,
    metrics,
    mcp
)
from livekit.agents.llm import function_tool
from livekit.plugins import openai, deepgram, silero, cartesia
from duckduckgo_search import DDGS
from github import Github

# Google API imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# uncomment to enable Krisp background voice/noise cancellation
# from livekit.plugins import noise_cancellation

# Load environment variables
load_dotenv(".env")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Scopes for Google Calendar and Gmail
SCOPES = [
    'https://www.googleapis.com/auth/calendar.events',
    'https://www.googleapis.com/auth/gmail.readonly'
]
MEMORY_FILE = "memory.json"

def get_google_creds():
    """Authenticate and return Google credentials."""
    creds = None
    if os.path.exists('token.json'):
        try:
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        except Exception:
            logger.warning("Token file is invalid or has wrong scopes.")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        
        if not creds:
            if not os.path.exists('credentials.json'):
                logger.error("credentials.json not found. Please download it from Google Cloud Console.")
                return None
                
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
            
    return creds

def get_calendar_service():
    """Return the Google Calendar service."""
    creds = get_google_creds()
    if creds:
        return build('calendar', 'v3', credentials=creds)
    return None

def get_gmail_service():
    """Return the Gmail service."""
    creds = get_google_creds()
    if creds:
        return build('gmail', 'v1', credentials=creds)
    return None

def load_memory():
    """Load memory from JSON file."""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load memory: {e}")
    return {}

def save_memory(memory):
    """Save memory to JSON file."""
    try:
        with open(MEMORY_FILE, 'w') as f:
            json.dump(memory, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save memory: {e}")

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


class Assistant(Agent):
    """Main voice assistant implementation."""
    
    def __init__(self):
        super().__init__(
            instructions="""You are a helpful and friendly voice AI assistant with system control capabilities.
            You speak clearly and naturally.
            
            CAPABILITIES:
            1. System Control: Open Explorer, Browser, Launch Apps (VS Code, etc.).
            2. Terminal: Run shell commands.
            3. File Management: Create/Delete folders and files.
            4. Calendar: Manage Google Calendar events.
            5. Web Search: Search the internet for real-time information using DuckDuckGo.
            6. GitHub: Manage repositories, issues, and read code.
            7. Memory: You have a long-term memory. Use it to save important user details, preferences, or notes.
            8. Gmail: Read emails to answer user questions.

            SAFETY RULES:
            - ALWAYS ask for confirmation before deleting files or folders.
            - ALWAYS ask for confirmation before running complex or potentially harmful terminal commands.
            - If a command fails, explain the error simply.
            """
        )
    
    @function_tool
    async def get_current_date_and_time(self, context: RunContext) -> str:
        """Get the current date and time."""
        current_datetime = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        return f"The current date and time is {current_datetime}"

    @function_tool
    async def launch_application(self, context: RunContext, app_name: str, target: str = "") -> str:
        """
        Launch an application or open a URL.
        app_name: 'browser', 'vscode', 'explorer', or specific app name.
        target: URL for browser, path for explorer/vscode.
        """
        try:
            if app_name.lower() == 'browser':
                if not target.startswith('http') and target:
                    target = 'https://' + target
                webbrowser.open(target if target else 'https://google.com')
                return f"Opened browser at {target}"
            
            elif app_name.lower() in ['vscode', 'code']:
                cmd = ['code', target] if target else ['code']
                subprocess.Popen(cmd, shell=True)
                return f"Opened VS Code at {target or 'default'}"
            
            elif app_name.lower() == 'explorer':
                path = target if target else "C:\\"
                os.startfile(path)
                return f"Opened Explorer at {path}"
                
            else:
                # Try generic launch
                subprocess.Popen([app_name, target] if target else [app_name], shell=True)
                return f"Attempted to launch {app_name}"
                
        except Exception as e:
            logger.error(f"Failed to launch {app_name}: {e}")
            return f"Failed to launch {app_name}: {e}"

    @function_tool
    async def run_terminal_command(self, context: RunContext, command: str) -> str:
        """
        Run a shell command in the terminal.
        WARNING: Use with caution. Ask for confirmation for destructive commands.
        """
        try:
            result = subprocess.run(
                command, 
                shell=True, 
                capture_output=True, 
                text=True,
                timeout=10
            )
            output = result.stdout if result.stdout else result.stderr
            return f"Command output:\n{output}"
        except Exception as e:
            return f"Command failed: {e}"

    @function_tool
    async def manage_files(self, context: RunContext, action: str, path: str) -> str:
        """
        Manage files and folders.
        action: 'create_folder', 'delete_folder', 'delete_file'
        path: Absolute path or relative to current working directory.
        """
        try:
            if action == 'create_folder':
                os.makedirs(path, exist_ok=True)
                return f"Created folder: {path}"
            
            elif action == 'delete_folder':
                if os.path.exists(path):
                    shutil.rmtree(path)
                    return f"Deleted folder: {path}"
                return "Folder not found."
            
            elif action == 'delete_file':
                if os.path.exists(path):
                    os.remove(path)
                    return f"Deleted file: {path}"
                return "File not found."
            
            return "Invalid action."
        except Exception as e:
            return f"File operation failed: {e}"

    @function_tool
    async def search_web(self, context: RunContext, query: str) -> str:
        """
        Search the web for information using DuckDuckGo.
        Use this to answer questions about current events, news, or specific facts.
        """
        try:
            results = DDGS().text(query, max_results=5)
            if not results:
                return "No results found."
            
            formatted_results = "Search Results:\n"
            for result in results:
                formatted_results += f"- {result['title']}: {result['body']}\n"
            return formatted_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return f"Search failed: {e}"

    @function_tool
    async def github_interact(self, context: RunContext, action: str, repo_name: str = "", title: str = "", body: str = "") -> str:
        """
        Interact with GitHub.
        action: 'list_issues', 'create_issue', 'get_file_content', 'list_repos'
        repo_name: 'owner/repo' (required for most actions)
        title: Issue title (required for create_issue)
        body: Issue body (optional for create_issue)
        """
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            return "GitHub token not found. Please set GITHUB_TOKEN in .env."
        
        try:
            g = Github(token)
            
            if action == 'list_repos':
                repos = [repo.full_name for repo in g.get_user().get_repos(sort="updated")[:5]]
                return f"Your recent repositories:\n" + "\n".join(repos)

            if not repo_name:
                return "Repository name is required for this action."
            
            repo = g.get_repo(repo_name)

            if action == 'list_issues':
                issues = repo.get_issues(state='open')[:5]
                if not issues.totalCount:
                    return f"No open issues found in {repo_name}."
                return f"Open issues in {repo_name}:\n" + "\n".join([f"#{i.number}: {i.title}" for i in issues])
            
            elif action == 'create_issue':
                if not title:
                    return "Issue title is required."
                issue = repo.create_issue(title=title, body=body)
                return f"Issue created: {issue.html_url}"
            
            elif action == 'get_file_content':
                # Assuming title is used as file path here for simplicity in voice command
                file_path = title 
                if not file_path:
                    return "File path (passed as title) is required."
                contents = repo.get_contents(file_path)
                return f"Content of {file_path}:\n{contents.decoded_content.decode()}"

            return "Invalid action."
        except Exception as e:
            logger.error(f"GitHub action failed: {e}")
            return f"GitHub action failed: {e}"

    @function_tool
    async def manage_memory(self, context: RunContext, action: str, key: str = "", value: str = "") -> str:
        """
        Manage long-term memory.
        action: 'save', 'retrieve', 'list', 'forget'
        key: The key to save/retrieve (e.g., 'favorite_color', 'project_id').
        value: The value to save (required for 'save').
        """
        memory = load_memory()
        
        if action == 'save':
            if not key or not value:
                return "Key and value are required to save memory."
            memory[key] = value
            save_memory(memory)
            return f"Saved: {key} = {value}"
        
        elif action == 'retrieve':
            if not key:
                return "Key is required to retrieve memory."
            return f"{key}: {memory.get(key, 'Not found')}"
        
        elif action == 'list':
            if not memory:
                return "Memory is empty."
            return "Stored memories:\n" + "\n".join([f"- {k}: {v}" for k, v in memory.items()])
        
        elif action == 'forget':
            if not key:
                return "Key is required to forget memory."
            if key in memory:
                del memory[key]
                save_memory(memory)
                return f"Forgot: {key}"
            return "Key not found."
            
        return "Invalid action."

    @function_tool
    async def add_calendar_event(self, context: RunContext, summary: str, start_time: str, duration_minutes: int = 60, description: str = "") -> str:
        """
        Add an event to Google Calendar.
        start_time should be in ISO format (e.g., '2023-10-27T10:00:00').
        If the user gives a relative time like 'tomorrow at 2pm', the LLM should convert it to ISO format based on current time.
        """
        try:
            service = get_calendar_service()
            if not service:
                return "Failed to access Google Calendar. Please check server logs for credentials issue."

            start_dt = datetime.fromisoformat(start_time)
            end_dt = start_dt + timedelta(minutes=duration_minutes)

            event = {
                'summary': summary,
                'description': description,
                'start': {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'UTC', # Assuming UTC or local, better to be explicit if possible but ISO usually carries offset if provided.
                },
                'end': {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'UTC',
                },
            }

            event = service.events().insert(calendarId='primary', body=event).execute()
            return f"Event created: {event.get('htmlLink')}"
        except Exception as e:
            logger.error(f"Failed to add calendar event: {e}")
            return f"Failed to add calendar event: {e}"

    @function_tool
    async def read_emails(self, context: RunContext, query: str = "", count: int = 3) -> str:
        """
        Read emails from Gmail.
        query: Search query (e.g., 'from:boss', 'is:unread', 'subject:meeting'). Default lists recent emails.
        count: Number of emails to retrieve (default 3).
        """
        try:
            service = get_gmail_service()
            if not service:
                return "Failed to access Gmail. Please check server logs for credentials issue."

            # List messages
            results = service.users().messages().list(userId='me', q=query, maxResults=count).execute()
            messages = results.get('messages', [])

            if not messages:
                return "No emails found."

            email_summaries = []
            for msg in messages:
                txt = service.users().messages().get(userId='me', id=msg['id']).execute()
                payload = txt.get('payload', {})
                headers = payload.get('headers', [])
                
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
                snippet = txt.get('snippet', '')
                
                email_summaries.append(f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}\n---")

            return "Recent Emails:\n" + "\n".join(email_summaries)
        except Exception as e:
            logger.error(f"Failed to read emails: {e}")
            return f"Failed to read emails: {e}"
    
    async def on_enter(self):
        """Called when the agent becomes active."""
        logger.info("Agent session started")
        
        # Generate initial greeting
        await self.session.generate_reply(
            instructions="Greet the user warmly and ask how you can help them today."
        )
    
    async def on_exit(self):
        """Called when the agent session ends."""
        logger.info("Agent session ended")


async def entrypoint(ctx: agents.JobContext):
    """Main entry point for the agent worker."""
    
    logger.info(f"Agent started in room: {ctx.room.name}")
    
    # Configure the voice pipeline
    session = AgentSession(
        # Speech-to-Text
        stt=openai.STT(),
        
        # Large Language Model
        llm=openai.LLM(
            model=os.getenv("LLM_CHOICE", "gpt-4.1-mini"),
            temperature=0.7,
        ),
        
        # Text-to-Speech
        tts=cartesia.TTS(),
        
        # Voice Activity Detection
        vad=silero.VAD.load(),
        
        # Turn detection strategy
        # turn_detection=MultilingualModel(), # Commented out to use default VAD

        # MCP servers
        # mcp_servers=[mcp.MCPServerHTTP(url="http://localhost:8089/mcp",)],
    )
    
    # Start the session
    await session.start(
        room=ctx.room,
        agent=Assistant(),
        # room_input_options=RoomInputOptions(
            # Enable noise cancellation
            # noise_cancellation=noise_cancellation.BVC(),
            # For telephony, use: noise_cancellation.BVCTelephony()
        # ),
        room_output_options=RoomOutputOptions(transcription_enabled=True),
    )
    
    # Handle session events
    @session.on("agent_state_changed")
    def on_state_changed(ev):
        """Log agent state changes."""
        logger.info(f"State: {ev.old_state} -> {ev.new_state}")
    
    @session.on("user_started_speaking")
    def on_user_speaking():
        """Track when user starts speaking."""
        logger.debug("User started speaking")
    
    @session.on("user_stopped_speaking")
    def on_user_stopped():
        """Track when user stops speaking."""
        logger.debug("User stopped speaking")


if __name__ == "__main__":
    # Run the agent using LiveKit CLI
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))