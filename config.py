"""
Configuration management for email digest.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # OpenAI API
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

    # Email settings
    RECIPIENT_EMAIL = os.getenv('RECIPIENT_EMAIL')

    # Analysis settings
    DAYS_LOOKBACK = int(os.getenv('DAYS_LOOKBACK', 7))
    MAX_EMAILS = int(os.getenv('MAX_EMAILS', 500))

    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        errors = []

        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY not set in .env file")

        if not cls.RECIPIENT_EMAIL:
            errors.append("RECIPIENT_EMAIL not set in .env file")

        if not os.path.exists('credentials.json'):
            errors.append("credentials.json not found. Download from Google Cloud Console.")

        if errors:
            print("Configuration errors:")
            for error in errors:
                print(f"  - {error}")
            return False

        return True
