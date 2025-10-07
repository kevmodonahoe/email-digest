# Email Digest Generator

Automatically processes your Gmail inbox and generates a weekly summary with:
- Most relevant news content
- Critical emails requiring response
- Recommendations for service unsubscriptions

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
# (optional) dev tooling
pip install -r requirements-dev.txt
pre-commit install
```

### 2. Set Up Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download the credentials and save as `credentials.json` in this directory

### 3. Configure Environment
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key and email
```

### 4. First Run (Authentication)
```bash
python main.py
```
This will open a browser for Gmail authentication. After authorizing, a `token.json` file will be created for future runs.

### 5. Set Up Cron Job (Optional)
Run weekly on Sundays at 8 AM:
```bash
crontab -e
# Add this line:
0 8 * * 0 cd /path/to/email-digest && /usr/bin/python3 main.py
```

## Usage

Run manually:
```bash
python main.py
```

The script will:
1. Fetch emails from the past week
2. Analyze and categorize them using AI
3. Generate a summary
4. Email the digest to you

## Development

- Run checks locally:
  - Ruff: `ruff check .`
  - Black (check): `black --check .`
  - Pre-commit all files: `pre-commit run --all-files`

## CI

This repo includes a GitHub Actions workflow that runs lint and format checks on push and PR.

## Security notes

- Do not commit `credentials.json`, `token.json`, or your `.env`. They are ignored via `.gitignore`.
- Keep your API keys in `.env` only.
