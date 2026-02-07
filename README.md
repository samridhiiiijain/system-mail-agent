# System Mail Agent

An intelligent, automated email processing system that runs 24/7, reads incoming alert emails, analyzes them using Google's Gemini LLM, classifies actions, and automatically sends structured notifications to appropriate team leads. Includes automatic crash recovery and server re-hit capabilities.

## ⚡ Quick Start

1. **Install dependencies**: `pip install -r requirements.txt`
2. **Set up Gmail API**: Follow `GMAIL_CREDENTIALS_SETUP.md` to get `credentials.json`
3. **Configure `.env`**: Copy `.env.example` to `.env` and fill in:
   - `GEMINI_API_KEY` (from [Google AI Studio](https://makersuite.google.com/app/apikey))
   - `SENDER_EMAIL` (your Gmail address)
   - Team lead emails (`REHIT_TEAM_LEAD`, `BACKEND_TEAM_LEAD`, `CODE_TEAM_LEAD`) - can be comma-separated for multiple recipients
4. **Run**: `python main.py`
5. **First run**: Authenticate with Google when prompted

See [Setup](#🛠️-setup) section below for detailed instructions.  
For end-to-end testing with mock tools, see [PROJECT_RUN.md](PROJECT_RUN.md).

## 🚀 Features

### Core Functionality
- **24/7 Continuous Monitoring**: Runs continuously, automatically checking for new emails at configurable intervals
- **Email Reading**: Automatically reads incoming emails using Gmail API with read/modify permissions
- **LLM Analysis**: Uses Google Gemini API to intelligently analyze email content
- **Action Classification**: Classifies emails into three action types:
  - **Re-hit action**: Requires re-running a process (automatically triggers re-hit on source server)
  - **Backend action**: Requires backend fix
  - **Code action**: Requires code changes
- **Automated Email Sending**: Sends structured professional emails to team leads based on action type
- **Server Filtering**: Only processes emails from configured allowed server domains for security
- **Email Marking**: Automatically marks processed emails as read to prevent reprocessing

### Reliability Features
- **Crash Recovery**: Automatically restarts up to 3 times on crashes with exponential backoff
- **Alert System**: Sends email alerts to main lead when manual intervention is required
- **Graceful Shutdown**: Handles Ctrl+C and system signals gracefully
- **Low CPU Usage**: Efficient polling with configurable intervals to minimize resource usage
- **State Persistence**: Tracks restart attempts across crashes

### Re-hit Capabilities
- **Automatic Re-hit**: Triggers re-hit actions on servers via HTTP endpoints or shell commands
- **Server-Specific Configuration**: Configure different re-hit endpoints for different servers
- **Status Reporting**: Includes re-hit success/failure status in notification emails

## 📋 Prerequisites

- Python 3.8 or higher
- Google account with Gmail access
- Google Cloud Project with Gmail API enabled
- Gemini API key from Google AI Studio

## 🛠️ Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Gmail API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Gmail API:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Gmail API"
   - Click "Enable"
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Desktop app" as application type
   - Download the credentials file
   - Save it as `credentials.json` in the project root
5. **Important**: Ensure the OAuth credentials include the `gmail.modify` scope (not just `gmail.readonly`)

See `GMAIL_CREDENTIALS_SETUP.md` for detailed instructions.

### 3. Set Up Gemini API

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the API key

### 4. Configure Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# Required: API Configuration
GEMINI_API_KEY=your_gemini_api_key_here
SENDER_EMAIL=your-email@gmail.com
GMAIL_CREDENTIALS_FILE=credentials.json

# Required: Team Lead Emails (comma-separated for multiple recipients)
REHIT_TEAM_LEAD=rehit-team-lead@example.com
BACKEND_TEAM_LEAD=backend-team-lead@example.com
CODE_TEAM_LEAD=code-team-lead@example.com

# Server Filtering (comma-separated)
ALLOWED_SERVER_DOMAINS=alerts.example.com,monitoring.company.com

# Re-hit Endpoints (format: server:endpoint,server:endpoint)
# For HTTP endpoints: server.com:https://api.server.com/rehit
# For commands: server.com:curl -X POST https://api.server.com/retry
REHIT_ENDPOINTS=example.com:https://api.example.com/rehit,server.com:curl -X POST https://api.server.com/retry

#Polling Configuration
POLL_INTERVAL_SECONDS=120  # Check for new emails every 120 seconds

# Crash Recovery Configuration
MAX_RESTART_ATTEMPTS=3  # Maximum restart attempts before alerting
MAIN_LEAD_EMAIL=main-lead@example.com  # Email(s) for crash notifications (comma-separated for multiple)
```

### 5. First Run Authentication

On first run, you'll be prompted to authenticate with Google:
1. A browser window will open for OAuth authentication
2. Sign in and grant permissions
3. A `token.json` file will be created for future runs

**Note**: If you change Gmail API scopes, delete `token.json` to re-authenticate.

## 🎯 Usage

### Running the System

Simply run:

```bash
python main.py
```

The system will:
1. Initialize all services
2. Start continuous monitoring
3. Process emails as they arrive
4. Run until you press `Ctrl+C` (graceful shutdown)

### Stopping the System

Press `Ctrl+C` to stop gracefully. The system will:
- Finish processing current emails
- Clear restart state
- Exit cleanly

## ☁️ Deploy on Vercel

The project can run on **Vercel** as a serverless cron: Vercel calls `/api/check_email` every 5 minutes instead of a long-running loop.

### 1. One-time Gmail token for serverless

Vercel has no browser for OAuth. Run **once locally** to get a token:

1. Install deps and configure `.env` (and `credentials.json`) as in [Setup](#🛠️-setup).
2. Run `python main.py`, complete the Google OAuth flow in the browser, then stop (Ctrl+C).
3. Open `token.json` and copy its **entire JSON** (single line is fine).

### 2. Deploy to Vercel

1. Push the repo to GitHub and [import the project in Vercel](https://vercel.com/new).
2. In the project **Settings → Environment Variables**, add at least:
   - `GEMINI_API_KEY` – your Gemini API key
   - `SENDER_EMAIL` – your Gmail address
   - `GMAIL_TOKEN_JSON` – paste the full contents of `token.json` (from step 1)
   - Same team-lead and config vars as in `.env` (e.g. `REHIT_TEAM_LEAD`, `BACKEND_TEAM_LEAD`, `CODE_TEAM_LEAD`, `ALLOWED_SERVER_DOMAINS`, `REHIT_ENDPOINTS`, etc.)
3. Deploy. No build command is required; Vercel will use the `api/` Python function.

### 3. Cron behavior

- **vercel.json** is set to trigger `GET /api/check_email` every 5 minutes (`*/5 * * * *`).
- Each run runs one “check inbox → process emails” cycle (same logic as one loop iteration of `main.py`).
- To change the schedule, edit the `crons` entry in `vercel.json` (cron syntax is in UTC).

### 4. Optional: lock down the endpoint

- To allow only Vercel’s cron (and not public GETs), leave `CRON_SECRET` unset; the handler allows requests with the Vercel cron User-Agent.
- To require a secret for **external** callers (e.g. your own cron), set `CRON_SECRET` in Vercel env and send `Authorization: Bearer <CRON_SECRET>` or header `x-cron-secret: <CRON_SECRET>` when calling the URL.

### 5. Manual run

You can trigger a run manually:

```bash
curl https://your-project.vercel.app/api/check_email
```

Response: `{"ok": true, "processed": 0}` or `{"error": "...", "processed": 0}`.

## ⚙️ Configuration

### Email Query

Edit `config.py` to customize which emails are processed:

```python
EMAIL_QUERY = 'is:unread label:inbox from:alerts@example.com'
```

You can use any [Gmail search query syntax](https://support.google.com/mail/answer/7190).

### Server Filtering

Only process emails from specific server domains:

```env
ALLOWED_SERVER_DOMAINS=alerts.example.com,monitoring.company.com
```

Leave empty to process emails from all servers.

### Re-hit Endpoints

Configure re-hit endpoints for different servers:

```env
# HTTP/HTTPS endpoints
REHIT_ENDPOINTS=example.com:https://api.example.com/rehit

# Shell commands
REHIT_ENDPOINTS=server.com:curl -X POST https://api.server.com/retry

# Multiple servers
REHIT_ENDPOINTS=server1.com:https://api1.com/rehit,server2.com:curl -X POST https://api2.com/retry
```

### Team Lead Emails

Configure team leads for each action type. You can specify multiple email addresses by separating them with commas:

```env
# Single or multiple team leads (comma-separated)
REHIT_TEAM_LEAD=lead1@example.com,lead2@example.com,lead3@example.com
BACKEND_TEAM_LEAD=backend-lead1@example.com,backend-lead2@example.com
CODE_TEAM_LEAD=code-lead@example.com,senior-dev@example.com
```

All specified recipients will receive the notification email in a single message (all recipients in the "To" field).

### Polling Interval

Adjust how often the system checks for new emails:

```env
POLL_INTERVAL_SECONDS=60  # Check every 60 seconds (default)
```

Lower values = more responsive but higher API usage  
Higher values = less API usage but slower email processing

### Crash Recovery

Configure automatic restart behavior:

```env
MAX_RESTART_ATTEMPTS=3  # Restart up to 3 times before alerting
```

**Multiple Main Leads**: You can specify multiple email addresses for crash notifications by separating them with commas:

```env
MAIN_LEAD_EMAIL=lead1@example.com,lead2@example.com,lead3@example.com
```

## 🔄 Workflow

1. **Email Detection**: System continuously monitors Gmail inbox for unread emails
2. **Server Filtering**: Only processes emails from configured allowed server domains
3. **Content Extraction**: Extracts subject, body, sender, and server information
4. **LLM Analysis**: Passes email content to Gemini LLM for intelligent analysis
5. **Action Classification**: LLM classifies the email into one of three action types:
   - **Re-hit**: Process needs to be re-run automatically
   - **Backend**: Backend issue requires fixing
   - **Code**: Code changes are required
6. **Re-hit Execution**: For re-hit actions, automatically triggers re-hit on the source server
7. **Email Generation**: Creates structured professional email with findings and re-hit status
8. **Auto-Send**: Sends email to appropriate team lead based on action type
9. **Mark as Read**: Marks processed emails as read to prevent reprocessing

## 📧 Email Format

The system sends structured emails with:

- **Subject**: Action type and alert classification (e.g., "Re-hit Required: Database Connection Error")
- **Body**:
  1. Alert type and classification
  2. LLM analyzed issue summary
  3. Original alert details (subject, from, date, server, message preview)
  4. Re-hit status (for re-hit actions)

## 🏗️ Architecture

### Components

- **main.py**: Main orchestration script with 24/7 monitoring and crash recovery
- **gmail_service.py**: Gmail API integration for reading and sending emails
- **llm_service.py**: Gemini LLM integration for email analysis
- **action_handler.py**: Processes classified actions and routes to appropriate handlers
- **email_template.py**: Generates structured professional email templates
- **rehit_service.py**: Handles automatic re-hit triggering on servers
- **config.py**: Centralized configuration management

## 🔧 Troubleshooting

### "Credentials file not found"
- Ensure `credentials.json` is in the project root
- Check that the file name matches `GMAIL_CREDENTIALS_FILE` in `.env`

### "GEMINI_API_KEY not found"
- Check that `.env` file exists and contains `GEMINI_API_KEY`
- Ensure the API key is valid

### "Authentication failed" or "Cannot mark emails as read"
- Delete `token.json` and run again to re-authenticate
- Ensure OAuth credentials include `gmail.modify` scope (not just `gmail.readonly`)
- Check that `gmail_service.py` uses `gmail.modify` scope

### "No emails found"
- Check your `EMAIL_QUERY` in `config.py`
- Verify you have unread emails matching the query
- Check `ALLOWED_SERVER_DOMAINS` if configured - emails from other servers are skipped

### "Emails being reprocessed"
- Ensure `gmail.modify` scope is enabled (not `gmail.readonly`)
- Delete `token.json` and re-authenticate
- Check that `mark_as_read()` is being called successfully

### "High CPU usage"
- Increase `POLL_INTERVAL_SECONDS` in `.env` (default: 60 seconds)
- Check for errors causing rapid retries

### "Crash recovery not working"
- Check that `restart_state.json` is being created
- Verify `MAIN_LEAD_EMAIL` is configured for crash alerts (can be comma-separated for multiple recipients)
- Ensure the process has write permissions in the project directory

### "Re-hit not triggering"
- Verify `REHIT_ENDPOINTS` is configured in `.env`
- Check server domain matches exactly (case-insensitive)
- For HTTP endpoints, verify the URL is accessible
- For commands, ensure the command is executable

## 📝 Customization

### LLM Configuration

Configure the Gemini model and temperature in `config.py`:

```python
GEMINI_MODEL = 'gemini-2.5-flash'  # Fast and stable
# Alternatives: 'gemini-2.0-flash-001', 'gemini-2.5-pro', 'gemini-pro-latest'

LLM_TEMPERATURE = 0.3  # Lower = more deterministic, Higher = more creative
```

### Modify LLM Behavior

Edit the prompt in `llm_service.py` to change how the LLM analyzes emails.

### Customize Email Templates

Modify `email_template.py` to change email formatting and content.

## 📚 Additional Documentation

- **SETUP.md**: Detailed setup instructions
- **SERVER_CONFIGURATION.md**: Server filtering and re-hit configuration guide
- **GMAIL_CREDENTIALS_SETUP.md**: Step-by-step Gmail API setup
- **CREATE_PROJECT_GUIDE.md**: Guide for creating similar projects
- **PROJECT_RUN.md**: End-to-end testing guide using mock tools

## 🔄 Dependencies

See `requirements.txt` for complete dependency list:
- `google-auth`, `google-auth-oauthlib`, `google-auth-httplib2` - Gmail API authentication
- `google-api-python-client` - Gmail API client
- `google-generativeai` - Gemini LLM integration
- `python-dotenv` - Environment variable management
- `requests` - HTTP requests for re-hit endpoints

All dependencies are pinned to specific versions for stability.
