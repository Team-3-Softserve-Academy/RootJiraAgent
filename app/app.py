import os
import textwrap

import requests
from requests.auth import HTTPBasicAuth
from google import genai
from dotenv import load_dotenv

load_dotenv()

JIRA_LINK = os.getenv('JIRA_LINK')
JIRA_EMAIL = os.getenv('JIRA_EMAIL')
JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN')
GEMINI_API_TOKEN = os.getenv('GEMINI_API_TOKEN')
DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL')

client = genai.Client(api_key=GEMINI_API_TOKEN)


def get_open_sprint_tickets():
    url = f"https://{JIRA_LINK}/rest/api/3/search/jql"

    auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)

    headers = {
        "Accept": "application/json"
    }
    query = {
        "jql": 'project = "ROOT" AND sprint in openSprints()',
        "fields": 'summary,assignee,status,description,comment,timeEstimate,customfield_10045,customfield_10016',
        "expand": "renderedFields",
    }

    response = requests.get(url, headers=headers, params=query, auth=auth, timeout=30)
    response.raise_for_status()

    return response.json()


def raw_description_to_text(raw_description):
    text = ""
    for block in raw_description.get('content', []):
        for item in block.get('content', []):
            if item.get('type') == 'text':
                text += item.get('text', '') + " "
    return text.strip()


def raw_criteria_to_text(raw_criteria):
    text = ""
    for block in raw_criteria.get('content', []):
        for item in block.get('content', []):
            if item.get('type') == 'text':
                text += item.get('text', '') + " "
            elif item.get('type') == 'listItem':
                for paragraph in item.get('content', []):
                    for piece in paragraph.get('content', []):
                        if piece.get('type') == 'text':
                            text += piece.get('text', '') + " "
                text += "\n"
    return text.strip()


def json_extractor(json_data):
    all_tickets_text = ""

    for ticket in json_data.get('issues', []):
        ticket_key = ticket.get('key')
        fields = ticket.get('fields', {})
        summary = fields.get('summary')
        story_points = fields.get('customfield_10016') or 'N/A'
        comments = fields.get('comment', {}).get('total', 0)
        status = fields.get('status') or {}.get('name', 'Unknown')
        owner = (fields.get('assignee') or {}).get('displayName', 'Unassigned')
        description = raw_description_to_text(fields.get('description') or {})
        acceptance_criteria = raw_criteria_to_text(fields.get('customfield_10045') or {})

        ticket_text = (
            f"Ticket {ticket_key},\n"
            f" Short task summary: {summary},\n"
            f" Description: {description},\n"
            f" Acceptance Criteria: {acceptance_criteria},\n"
            f" Owner: {owner}\n"
            f" Status: {status},\n"
            f" Story points: {story_points},\n"
            f" Comments: {comments}\n"
        )
        print(ticket_text)
        all_tickets_text += ticket_text

    return all_tickets_text


def ai_summary_and_rating(tickets, report):
    gemini_response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=f"{report}\n\n{tickets}",
    )
    return gemini_response


def discord_message(clean_report):
    data = {"content": clean_report}

    discord_response = requests.post(DISCORD_WEBHOOK_URL, json=data, timeout=30)

    if discord_response.status_code == 204:
        print("Message sent successfully to Discord.")
    else:
        print(f"Failed to send message to Discord. Status code: {discord_response.status_code}, Response: {discord_response.text}")

    return discord_response


def message_cutter(text):
    message = textwrap.wrap(
        text, width=1800, break_long_words=False, replace_whitespace=False
    )

    for part in message:
        discord_message(part)


def run_report(instructions_file):
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    instructions_path = os.path.join(repo_root, 'instructions', instructions_file)

    with open(instructions_path, 'r', encoding='utf-8') as file:
        report_content = file.read()

    response_data = get_open_sprint_tickets()
    tickets = json_extractor(response_data)

    gemini_response = ai_summary_and_rating(tickets, report_content)
    print(gemini_response.text)

    message_cutter(gemini_response.text)
