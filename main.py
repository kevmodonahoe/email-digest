#!/usr/bin/env python3
"""
Email Digest Generator - Main entry point
Fetches emails, analyzes them, and sends a weekly digest.
"""
import sys
from datetime import datetime
from config import Config
from gmail_client import GmailClient
from email_analyzer import EmailAnalyzer


def main():
    """Main execution function."""
    print("=" * 60)
    print("Email Digest Generator")
    print("=" * 60)
    print()

    # Validate configuration
    if not Config.validate():
        print("\nPlease fix configuration errors and try again.")
        print("See README.md for setup instructions.")
        sys.exit(1)

    print(f"Configuration:")
    print(f"  Days lookback: {Config.DAYS_LOOKBACK}")
    print(f"  Recipient: {Config.RECIPIENT_EMAIL}")
    print()

    try:
        # Step 1: Initialize Gmail client and authenticate
        print("Step 1: Authenticating with Gmail...")
        gmail = GmailClient()
        print()

        # Step 2: Fetch emails
        print(f"Step 2: Fetching emails from past {Config.DAYS_LOOKBACK} days...")
        emails = gmail.fetch_emails(
            days_back=Config.DAYS_LOOKBACK,
            max_results=Config.MAX_EMAILS
        )

        if not emails:
            print("\nNo emails found. Exiting.")
            sys.exit(0)

        print()

        # Step 3: Analyze and categorize emails
        print("Step 3: Analyzing emails with AI...")
        analyzer = EmailAnalyzer(api_key=Config.OPENAI_API_KEY)
        categorized_emails = analyzer.analyze_emails(emails)
        print()

        # Step 4: Generate summary
        print("Step 4: Generating digest summary...")
        summary_html = analyzer.generate_summary(categorized_emails)
        print()

        # Step 5: Send digest email
        print("Step 5: Sending digest email...")
        subject = f"📧 Weekly Email Digest - {datetime.now().strftime('%B %d, %Y')}"
        success = gmail.send_email(
            to=Config.RECIPIENT_EMAIL,
            subject=subject,
            body=summary_html
        )

        if success:
            print()
            print("=" * 60)
            print("✓ Email digest sent successfully!")
            print("=" * 60)
        else:
            print("\n⚠ Failed to send email digest")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
