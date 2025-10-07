"""
Gmail API client for fetching and sending emails.
"""
import os
import base64
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/gmail.send']


class GmailClient:
    """Client for interacting with Gmail API."""

    def __init__(self):
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API using OAuth2."""
        creds = None

        # Check if token.json exists (previous authentication)
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)

        # If no valid credentials, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists('credentials.json'):
                    raise FileNotFoundError(
                        "credentials.json not found. Please download OAuth credentials from Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
                creds = flow.run_local_server(port=0)

            # Save credentials for future runs
            with open('token.json', 'w') as token:
                token.write(creds.to_json())

        self.service = build('gmail', 'v1', credentials=creds)
        print("✓ Successfully authenticated with Gmail API")

    def fetch_emails(self, days_back=7, max_results=500):
        """
        Fetch emails from the past N days.

        Args:
            days_back: Number of days to look back
            max_results: Maximum number of emails to fetch

        Returns:
            List of email dictionaries with id, subject, from, date, snippet, body
        """
        # Calculate date for query
        after_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')
        query = f'after:{after_date}'

        print(f"Fetching emails from the past {days_back} days...")

        try:
            # Get list of message IDs
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])

            if not messages:
                print("No emails found.")
                return []

            print(f"Found {len(messages)} emails. Fetching details...")

            emails = []
            for i, message in enumerate(messages, 1):
                if i % 50 == 0:
                    print(f"  Processed {i}/{len(messages)} emails...")

                email_data = self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)

            print(f"✓ Successfully fetched {len(emails)} emails")
            return emails

        except Exception as e:
            print(f"Error fetching emails: {e}")
            return []

    def _get_email_details(self, message_id):
        """Get detailed information for a specific email."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            headers = message['payload']['headers']

            # Extract key header information
            subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), 'No Subject')
            from_email = next((h['value'] for h in headers if h['name'].lower() == 'from'), 'Unknown')
            date = next((h['value'] for h in headers if h['name'].lower() == 'date'), 'Unknown')

            # Extract List-Unsubscribe header if present
            list_unsubscribe = next((h['value'] for h in headers if h['name'].lower() == 'list-unsubscribe'), None)

            # Get email body
            body = self._get_email_body(message['payload'])
            snippet = message.get('snippet', '')

            # Extract unsubscribe link from body
            unsubscribe_link = self._extract_unsubscribe_link(body)

            return {
                'id': message_id,
                'subject': subject,
                'from': from_email,
                'date': date,
                'snippet': snippet,
                'body': body[:5000],  # Limit body to first 5000 chars for analysis
                'list_unsubscribe': list_unsubscribe,
                'unsubscribe_link': unsubscribe_link
            }

        except Exception as e:
            print(f"Error getting email details for {message_id}: {e}")
            return None

    def _get_email_body(self, payload):
        """Extract email body from payload."""
        body = ''

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html' and not body:
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
        elif 'body' in payload and 'data' in payload['body']:
            body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')

        return body

    def _extract_unsubscribe_link(self, body):
        """Extract unsubscribe link from email body."""
        import re

        if not body:
            return None

        # Common unsubscribe link patterns
        patterns = [
            r'<a[^>]+href=["\']([^"\']*unsubscribe[^"\']*)["\']',
            r'https?://[^\s<>"]+unsubscribe[^\s<>"]*',
            r'<a[^>]+href=["\']([^"\']*opt-out[^"\']*)["\']',
            r'https?://[^\s<>"]+opt-out[^\s<>"]*',
        ]

        for pattern in patterns:
            match = re.search(pattern, body, re.IGNORECASE)
            if match:
                # Return the captured group if it exists, otherwise the full match
                return match.group(1) if match.lastindex else match.group(0)

        return None

    def send_email(self, to, subject, body):
        """
        Send an email via Gmail.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (HTML supported)
        """
        try:
            message = MIMEText(body, 'html')
            message['to'] = to
            message['subject'] = subject

            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

            self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()

            print(f"✓ Email sent successfully to {to}")
            return True

        except Exception as e:
            print(f"Error sending email: {e}")
            return False
