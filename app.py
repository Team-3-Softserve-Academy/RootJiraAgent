import requests
import json
from requests.auth import HTTPBasicAuth
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

JIRA_LINK = os.getenv('JIRA_DOMAIN')
JIRA_EMAIL = os.getenv('JIRA_EMAIL')
JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN')
GEMINI_API_TOKEN = os.getenv('GEMINI_API_TOKEN')

url = f"https://{JIRA_LINK}/rest/api/3/search/jql"

auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
client = genai.Client(api_key=GEMINI_API_TOKEN)

headers = {
  "Accept": "application/json"
}
query = {
  "jql": 'project = "ROOT" AND sprint in openSprints()',
#   'nextPageToken': '<string>',
#   'maxResults': '10',
  "fields": 'summary,assignee,status,description,CATEGORY,text,comment,timeEstimate,customfield_10045',
  "expand": "renderedFields",
  # 'reconcileIssues': '{reconcileIssues}'
}

response = requests.request(
   "GET",
   url,
   headers=headers,
   params=query,
   auth=auth
)

response_data =  response.json()


with open('data.json', 'w') as f:
    json.dump(response_data, f, indent=4,)

response_data =  response.json()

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
      description = raw_description_to_text(fields.get('description') or {})
      acceptance_criteria = raw_criteria_to_text(fields.get('customfield_10045') or {})

      ticket_text = f"Ticket {ticket_key},
        \n Short task summary :{summary},
        \n Description:{description},
        \n Acceptance Criteria: {acceptance_criteria}\n"
      print(ticket_text)
      all_tickets_text += ticket_text

  return all_tickets_text

json_out = json_extractor(response_data)

with open('data.txt', 'w', encoding='utf-8') as f:
    f.write(json_out)

uploaded_file = client.files.upload(file='data.txt')

gemini_response = client.models.generate_content(
    model='gemini-3.5-flash-lite',
    contents={'text': f' {json_out} please summarize the above text and provide a rating based on the filled-in information, rate how well the tasks are described and other jira standards.'},
    config={
        'temperature': 0,
        'top_p': 0.95,
        'top_k': 20,
    },
)

print(gemini_response)
