"""
Email analysis and categorization using OpenAI.
"""
import os
import json
from openai import OpenAI


class EmailAnalyzer:
    """Analyzes and categorizes emails using LLM."""

    def __init__(self, api_key=None):
        self.client = OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY'))

    def analyze_emails(self, emails):
        """
        Analyze a batch of emails and categorize them.

        Args:
            emails: List of email dictionaries

        Returns:
            Dictionary with categorized emails and analysis
        """
        print(f"Analyzing {len(emails)} emails with AI...")

        # Prepare email summaries for analysis
        email_summaries = []
        for i, email in enumerate(emails):
            email_summaries.append({
                'index': i,
                'subject': email['subject'],
                'from': email['from'],
                'snippet': email['snippet']
            })

        # Analyze in batches if needed (to avoid token limits)
        batch_size = 100
        all_categorizations = []

        for i in range(0, len(email_summaries), batch_size):
            batch = email_summaries[i:i + batch_size]
            categorization = self._categorize_batch(batch)
            all_categorizations.extend(categorization)

        # Organize results
        results = {
            'critical_responses_needed': [],
            'news_and_updates': [],
            'unsubscribe_candidates': [],
            'other': []
        }

        for cat in all_categorizations:
            email_idx = cat['index']
            email = emails[email_idx]
            email['ai_category'] = cat['category']
            email['ai_reason'] = cat['reason']
            email['ai_priority'] = cat.get('priority', 'medium')

            category_key = cat['category']
            if category_key in results:
                results[category_key].append(email)
            else:
                results['other'].append(email)

        print(f"✓ Categorization complete:")
        print(f"  - Critical responses: {len(results['critical_responses_needed'])}")
        print(f"  - News/updates: {len(results['news_and_updates'])}")
        print(f"  - Unsubscribe candidates: {len(results['unsubscribe_candidates'])}")
        print(f"  - Other: {len(results['other'])}")

        return results

    def _categorize_batch(self, email_batch):
        """Categorize a batch of emails using LLM."""
        prompt = f"""Analyze these emails and categorize each one. For each email, determine:
1. Category: "critical_responses_needed", "news_and_updates", "unsubscribe_candidates", or "other"
2. Reason: Brief explanation of why it fits that category
3. Priority: "high", "medium", or "low"

Categories:
- critical_responses_needed: Emails requiring a response (from real people, time-sensitive, questions directed at you)
- news_and_updates: Newsletters, articles, updates from services/platforms that contain relevant information
- unsubscribe_candidates: Marketing emails, promotions, unwanted newsletters, repetitive automated emails, recruiting emails
- other: Everything else (including emails that might be borderline critical but you're unsure about)

IMPORTANT RULES:
- Recruiting emails (job opportunities, talent acquisition) should go to "unsubscribe_candidates"
- Fidelity Investments "Vote now!" emails should go to "unsubscribe_candidates"
- If an email is from "Kevin Donahoe" or "kev.j.donahoe@gmail.com" and appears to be a reply/draft, categorize as "other" with reason "Own reply/draft"

Emails to analyze:
{json.dumps(email_batch, indent=2)}

Return ONLY a JSON object with this structure:
{{
  "categorizations": [
    {{
      "index": 0,
      "category": "critical_responses_needed",
      "reason": "Direct question from colleague",
      "priority": "high"
    }}
  ]
}}"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert email triage assistant. Analyze emails and categorize them accurately."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )

            result = json.loads(response.choices[0].message.content)

            # Handle both array and object with array responses
            if isinstance(result, dict) and 'categorizations' in result:
                return result['categorizations']
            elif isinstance(result, dict) and 'emails' in result:
                return result['emails']
            elif isinstance(result, list):
                return result
            else:
                print(f"Unexpected response format: {result}")
                return []

        except Exception as e:
            print(f"Error categorizing emails: {e}")
            # Return default categorizations
            return [{'index': email['index'], 'category': 'other', 'reason': 'Analysis failed', 'priority': 'medium'}
                    for email in email_batch]

    def generate_summary(self, categorized_emails):
        """
        Generate a comprehensive weekly digest summary.

        Args:
            categorized_emails: Dictionary of categorized emails

        Returns:
            HTML formatted summary
        """
        print("Generating weekly digest summary...")

        # Calculate totals
        total_emails = sum(len(emails) for emails in categorized_emails.values())

        # Prepare data for summary
        summary_data = {
            'total_count': total_emails,
            'critical_count': len(categorized_emails['critical_responses_needed']),
            'news_count': len(categorized_emails['news_and_updates']),
            'unsubscribe_count': len(categorized_emails['unsubscribe_candidates']),
            'other_count': len(categorized_emails['other']),
            'critical_emails': [
                {
                    'subject': e['subject'],
                    'from': e['from'],
                    'date': e['date'],
                    'reason': e['ai_reason'],
                    'priority': e['ai_priority']
                }
                for e in categorized_emails['critical_responses_needed'][:15]
            ],
            'news_highlights': [
                {
                    'subject': e['subject'],
                    'from': e['from'],
                    'date': e['date'],
                    'snippet': e['snippet']
                }
                for e in categorized_emails['news_and_updates'][:20]
            ],
            'unsubscribe_suggestions': [
                {
                    'from': e['from'],
                    'reason': e['ai_reason'],
                    'unsubscribe_link': e.get('unsubscribe_link') or e.get('list_unsubscribe')
                }
                for e in categorized_emails['unsubscribe_candidates'][:15]
            ],
            'other_emails': [
                {
                    'subject': e['subject'],
                    'from': e['from'],
                    'reason': e['ai_reason']
                }
                for e in categorized_emails['other'][:10]
            ]
        }

        prompt = f"""Create a weekly email digest summary in HTML format based on this data:

{json.dumps(summary_data, indent=2)}

Requirements:
1. START WITH METRICS SECTION at the very top:
   - Large title: "Weekly Email Digest"
   - Stats bar with colored badges showing: Total emails, Critical (red/orange), News (blue), Unsubscribe (gray), Other (light gray)
   - Make the metrics visually prominent with colors and spacing

2. Section 1: "🔴 Critical Emails Requiring Response"
   - List each email with: Subject (bold), From, Date/Time, Reason
   - Sort by priority (high first)
   - Use red/orange accents

3. Section 2: "📰 News & Updates Highlights"
   - List each with: Subject (bold), From, Date/Time, Brief snippet
   - Use blue accents

4. Section 3: "🚫 Unsubscribe Recommendations"
   - List sender, reason, and clickable "Unsubscribe" link (if available)
   - If unsubscribe_link is null/None, show "No direct link available"
   - Use gray styling

5. Section 4: "❓ Other Emails (For Review)"
   - Show ~10 emails that might be borderline critical
   - Include: Subject, From, AI's reason for uncertainty
   - This helps tune categorization

6. Styling:
   - Clean, professional HTML with inline CSS
   - Readable fonts, good spacing
   - Mobile-friendly
   - Scannable with clear section headers

Return only the HTML, no markdown code blocks."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert at creating clear, actionable email digest summaries."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )

            html_summary = response.choices[0].message.content
            print("✓ Summary generated successfully")
            return html_summary

        except Exception as e:
            print(f"Error generating summary: {e}")
            return self._generate_fallback_summary(categorized_emails)

    def _generate_fallback_summary(self, categorized_emails):
        """Generate a basic HTML summary if AI generation fails."""
        html = "<html><body><h1>Weekly Email Digest</h1>"

        html += f"<h2>Critical Responses Needed ({len(categorized_emails['critical_responses_needed'])})</h2><ul>"
        for email in categorized_emails['critical_responses_needed'][:10]:
            html += f"<li><strong>{email['subject']}</strong> - {email['from']}</li>"
        html += "</ul>"

        html += f"<h2>News & Updates ({len(categorized_emails['news_and_updates'])})</h2><ul>"
        for email in categorized_emails['news_and_updates'][:15]:
            html += f"<li><strong>{email['subject']}</strong> - {email['from']}</li>"
        html += "</ul>"

        html += f"<h2>Unsubscribe Candidates ({len(categorized_emails['unsubscribe_candidates'])})</h2><ul>"
        for email in categorized_emails['unsubscribe_candidates'][:10]:
            html += f"<li>{email['from']}</li>"
        html += "</ul>"

        html += "</body></html>"
        return html
