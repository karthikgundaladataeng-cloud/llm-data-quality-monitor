"""Slack reporter — sends quality alerts with LLM-generated summaries to Slack."""
import logging
import os
from typing import Dict, Any

import requests

logger = logging.getLogger(__name__)


class SlackReporter:
    """Sends data quality alerts to a Slack channel via incoming webhooks."""

    def __init__(self, webhook_url: str = None, channel: str = "#data-quality"):
        self.webhook_url = webhook_url or os.environ.get("SLACK_WEBHOOK_URL", "")
        self.channel = channel

    def send_alert(self, quality_report: Dict[str, Any], llm_summary: str = None) -> bool:
        """Send a formatted quality alert to Slack."""
        if not self.webhook_url:
            logger.warning("No Slack webhook URL configured.")
            return False

        table = quality_report.get("table_name", "unknown")
        issue_count = quality_report.get("issue_count", 0)
        row_count = quality_report.get("row_count", 0)

        severity_emoji = {"critical": ":red_circle:", "high": ":orange_circle:", "medium": ":yellow_circle:", "low": ":white_circle:"}
        issues = quality_report.get("issues", [])

        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": f":mag: Data Quality Alert: {table}"}},
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Table:*\n`{table}`"},
                    {"type": "mrkdwn", "text": f"*Rows Scanned:*\n{row_count:,}"},
                    {"type": "mrkdwn", "text": f"*Issues Found:*\n{issue_count}"},
                ],
            },
        ]

        if llm_summary:
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*AI Summary:*\n{llm_summary}"},
            })

        if issues:
            issue_lines = []
            for issue in issues[:5]:
                emoji = severity_emoji.get(issue.get("severity", "low"), ":white_circle:")
                issue_lines.append(f"{emoji} {issue.get('message', str(issue))}")
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "*Top Issues:*\n" + "\n".join(issue_lines)},
            })

        payload = {"channel": self.channel, "blocks": blocks}
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=10)
            resp.raise_for_status()
            logger.info(f"Slack alert sent for table: {table}")
            return True
        except Exception as e:
            logger.error(f"Slack notification failed: {e}")
            return False
