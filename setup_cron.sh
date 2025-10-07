#!/bin/bash
# Setup script for cron job
# Run weekly on Sundays at 8 AM

# Get absolute path to project directory
PROJECT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PYTHON_PATH=$(which python3)

echo "Setting up cron job for Email Digest Generator"
echo "Project directory: $PROJECT_DIR"
echo "Python path: $PYTHON_PATH"
echo ""

# Create cron job entry
CRON_ENTRY="0 8 * * 0 cd $PROJECT_DIR && $PYTHON_PATH main.py >> $PROJECT_DIR/cron.log 2>&1"

echo "This will add the following cron job:"
echo "$CRON_ENTRY"
echo ""
echo "This runs every Sunday at 8:00 AM"
echo ""

read -p "Do you want to add this cron job? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -
    echo "✓ Cron job added successfully!"
    echo ""
    echo "To view your cron jobs: crontab -l"
    echo "To remove this cron job: crontab -e"
    echo "Logs will be written to: $PROJECT_DIR/cron.log"
else
    echo "Cron job not added."
fi
