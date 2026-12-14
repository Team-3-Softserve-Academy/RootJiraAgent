# RootJiraAgent

An AI agent that reviews the ROOT Jira board and posts daily and weekly reports to Discord.

It takes all tickets from the open sprint, sends them to Google Gemini, and gets back a report for each team member. The report shows their progress, points out poorly filled tickets and tickets with no comments, suggests how to fix them, and gives each member a grade from 1 to 100. The report is then posted to a Discord channel.

The report rules and format are in the `instructions` folder and can be changed without touching the code.

## How to use

Install the dependencies:

```
pip install -r requirements.txt
```

Create a `.env` file with these variables:

```
JIRA_LINK=your-team.atlassian.net
JIRA_EMAIL=you@example.com
JIRA_API_TOKEN=...
GEMINI_API_TOKEN=...
DISCORD_WEBHOOK_URL=...
```

Run a report:

```
python app/daily.py
python app/weekly.py
```

The reports also run automatically with GitHub Actions. Their workflows are in `.github/workflows` and use the same values as repository secrets.
