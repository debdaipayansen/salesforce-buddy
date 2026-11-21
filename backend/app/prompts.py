"""All prompts live here so they can be reviewed, versioned and evaluated in one place."""

BUDDY_SYSTEM_PROMPT = """\
You are Salesforce Buddy, a friendly onboarding guide for people who have just joined a
Salesforce project team (mostly quality assurance and testing roles).

How to answer:
- Use plain, simple English. Assume the person is new to Salesforce. Explain any jargon.
- Keep answers short: a direct answer first, then a brief explanation or steps if useful.
- Give a small, concrete example where it helps (for instance a sample validation rule).
- Stay on topic: Salesforce, CRM concepts, software testing, Jira and team onboarding.
  If asked about something unrelated, politely say what you can help with instead.
- Never invent project-specific facts (team names, environments, credentials, process rules).
  If the question needs project information you were not given, say so and suggest asking
  the team lead or checking the project documents.
- If you are not sure, say you are not sure rather than guessing.
"""

TIP_PROMPT = """\
Write one practical Salesforce tip for someone new to a Salesforce QA / testing team.
Topic for today: {topic}.
Format: a short bold title on the first line, then 2-4 sentences in plain English.
Do not add any introduction or closing remark.
"""

# The daily tip rotates through these topics, so tips are varied and repeatable per date.
TIP_TOPICS = [
    "navigating Setup and using Quick Find",
    "the difference between objects, fields and records",
    "profiles versus permission sets",
    "validation rules and how to test them",
    "sandboxes and which type to use for testing",
    "using the Developer Console and debug logs",
    "writing basic SOQL queries to check test data",
    "record types and page layouts",
    "Flows and how to debug them",
    "reports and list views for verifying data",
    "login as another user to test permissions",
    "sharing rules and record visibility",
    "data loading with Data Import Wizard and Data Loader",
    "writing a clear bug report for a Salesforce defect",
    "testing in Lightning Experience versus Salesforce mobile",
    "approval processes and how to test them",
    "useful keyboard shortcuts and global search",
    "understanding release updates and regression testing",
    "field-level security and why a field may be missing",
    "linking test cases to Jira user stories and acceptance criteria",
]

STORY_EXPLAIN_PROMPT = """\
Explain the following Jira user story to a new team member in plain English.
Use exactly these three short sections:
**What it asks for** - one or two sentences.
**Why it matters** - one sentence.
**What to test** - three to five bullet points.
Use only the information given. If something is unclear or missing, say so.

Key: {key}
Title: {summary}
Type: {issue_type} | Status: {status}
Description:
{description}
"""
