# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Email Digest Generator** - Automated weekly email analysis and summarization tool that processes Gmail inbox, categorizes emails using AI, and sends a formatted digest with actionable insights.

## What It Does

1. **Fetches emails** from Gmail via API (configurable lookback period, default 7 days)
2. **Analyzes & categorizes** using OpenAI GPT-4o-mini:
   - Critical responses needed (personal, time-sensitive)
   - News & updates (newsletters, articles)
   - Unsubscribe candidates (marketing, recruiting, noise)
   - Other (borderline/uncertain categorization)
3. **Generates HTML digest** using GPT-4o with:
   - Color-coded metrics dashboard
   - Timestamped critical emails and news
   - Unsubscribe links for noise emails
   - "Other" section for tuning categorization
4. **Emails digest** to user automatically

## Commands

```bash
# Install dependencies
pip3 install -r requirements.txt

# Run manually
python3 main.py

# Set up weekly cron job (Sundays at 8 AM)
./setup_cron.sh
```

## Architecture

### Core Components

- **`main.py`** - Orchestrator: validates config, coordinates workflow
- **`gmail_client.py`** - Gmail API integration:
  - OAuth2 authentication with token caching
  - Email fetching with pagination
  - Unsubscribe link extraction (body parsing + List-Unsubscribe header)
  - Email sending (HTML format)
- **`email_analyzer.py`** - AI-powered analysis:
  - Batch categorization (100 emails/batch to avoid token limits)
  - Custom filtering rules (excludes own replies, recruiting, specific senders)
  - HTML digest generation with formatting requirements
- **`config.py`** - Environment-based configuration with validation

### Key Technical Decisions

1. **Two-model approach**:
   - `gpt-4o-mini` for categorization (cheap, fast, sufficient accuracy)
   - `gpt-4o` for summary generation (better creative writing/formatting)
   - Cost: ~$0.15-0.25 per 450 emails

2. **JSON response format**:
   - OpenAI's `response_format={"type": "json_object"}` requires wrapper object, not raw arrays
   - Prompt must request: `{"categorizations": [...]}`  not just `[...]`

3. **Batch processing**:
   - 100 emails per AI call to stay under token limits
   - Process 450+ emails in ~5 batches sequentially

4. **Unsubscribe link extraction**:
   - Dual approach: Gmail `List-Unsubscribe` header + regex body parsing
   - Fallback gracefully if neither available

5. **Custom filtering rules**:
   - LLM handles complex rules (e.g., "exclude my own replies but keep replies to my emails")
   - Embedded in system prompt rather than post-processing

### Data Flow

```
Gmail API → fetch emails with metadata
    ↓
Extract: subject, from, date, body, unsubscribe links
    ↓
Batch into groups of 100
    ↓
GPT-4o-mini: categorize each batch
    ↓
Aggregate results by category
    ↓
GPT-4o: generate formatted HTML digest
    ↓
Gmail API: send digest email
```

## Configuration

**Environment Variables** (`.env`):
- `OPENAI_API_KEY` - Required, pay-as-you-go API access
- `RECIPIENT_EMAIL` - Where to send digest
- `DAYS_LOOKBACK` - Default 7, how far back to fetch emails

**OAuth Credentials** (`credentials.json`):
- Download from Google Cloud Console
- OAuth 2.0 Client ID (Desktop app type)
- Scopes: `gmail.readonly`, `gmail.send`

**Token Caching** (`token.json`):
- Auto-generated after first auth
- Stores refresh token for future runs
- Delete to re-authenticate

## Gotchas & Lessons Learned

### 1. JSON Response Format Issue
**Problem**: AI calls were hanging indefinitely with `response_format={"type": "json_object"}`.

**Root cause**: OpenAI's JSON mode requires a JSON **object** at the root, not an array. Prompt requested `[...]` but API expected `{...}`.

**Solution**: Changed prompt to request `{"categorizations": [...]}` wrapper.

### 2. Python Output Buffering
**Problem**: `print()` statements not showing in real-time monitoring.

**Solution**: Run with `python3 -u main.py` (unbuffered mode) for live output.

### 3. ChatGPT Plus ≠ API Credits
**Common confusion**: ChatGPT Plus subscription ($20/month) does not include API credits.

**Reality**: API is separate pay-as-you-go billing. Must add credits at platform.openai.com/billing.

### 4. Gmail API Scopes
**Issue**: Initially only requested `gmail.readonly`, couldn't send digest.

**Fix**: Added `gmail.send` scope, required re-authentication (delete `token.json`).

### 5. Own Reply Detection
**Challenge**: Gmail shows own replies/drafts as "new" emails in inbox.

**Solution**: LLM instruction to categorize emails from user's own address as "other" unless they're replies TO the user's emails. More reliable than regex parsing threading.

### 6. Unsubscribe Link Reliability
**Challenge**: Many emails hide unsubscribe links or use non-standard formats.

**Solution**: Try both Gmail header (`List-Unsubscribe`) and regex body parsing. Accept that some won't have links.

### 7. Rate Limiting Concerns
**Potential issue**: Processing 450+ emails with 5+ AI calls could hit rate limits.

**Current status**: No issues observed with current volume. Monitor if scaling up.

## Customization

### Adding Custom Filter Rules

Edit the prompt in `email_analyzer.py` → `_categorize_batch()`:

```python
IMPORTANT RULES:
- Recruiting emails → "unsubscribe_candidates"
- Emails from @company.com → "critical_responses_needed"
- Subject contains "Invoice" → "critical_responses_needed"
```

### Adjusting Categorization

The LLM is generally good but may miscategorize edge cases. The "Other" section in the digest helps identify these for tuning.

### Cost Optimization

- Use `gpt-4o-mini` for summary too (change in `email_analyzer.py` line 236)
- Reduce `DAYS_LOOKBACK` to process fewer emails
- Decrease batch sizes or skip less important categories

## Future Enhancements

- **Thread detection**: Group email conversations together
- **Smart scheduling**: Run only when inbox is active
- **Reply drafting**: AI-suggested responses for critical emails
- **Historical trends**: Track email volume/categories over time
- **Multi-account support**: Process multiple Gmail accounts
