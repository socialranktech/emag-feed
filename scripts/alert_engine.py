import requests
import json
import os
import logging

logger = logging.getLogger(__name__)

def send_slack_alert(valid_count, rejected_count):
    """
    Sends a summary alert to a Slack Webhook if the SLACK_WEBHOOK_URL env variable is set.
    """
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    
    if not webhook_url:
        logger.warning("SLACK_WEBHOOK_URL environment variable not set. Skipping Slack alert.")
        return

    # Determine status color
    if rejected_count == 0:
        color = "#36a64f" # Green
        status_text = "All products valid!"
    elif valid_count == 0:
        color = "#ff0000" # Red
        status_text = "CRITICAL FAILURE: 0 valid products."
    else:
        color = "#ffcc00" # Yellow
        status_text = "Completed with some rejected products."

    payload = {
        "attachments": [
            {
                "color": color,
                "title": "✅ eMAG Feed Generation Complete",
                "text": status_text,
                "fields": [
                    {
                        "title": "Valid Products Exported",
                        "value": str(valid_count),
                        "short": True
                    },
                    {
                        "title": "Rejected Products",
                        "value": str(rejected_count),
                        "short": True
                    }
                ],
                "footer": "eMAG Automation System"
            }
        ]
    }

    try:
        response = requests.post(
            webhook_url, 
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        if response.status_code != 200:
            logger.error(f"Failed to send Slack alert. Status Code: {response.status_code}, Response: {response.text}")
        else:
            logger.info("Successfully sent Slack alert.")
    except Exception as e:
        logger.error(f"Exception occurred while sending Slack alert: {e}")
