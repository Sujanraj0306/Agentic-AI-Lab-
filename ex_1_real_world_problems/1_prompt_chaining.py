# Workflow 1: Prompt Chaining
#
# One big job is split into small steps. The output of one step
# becomes the input of the next one. Between steps we can add a
# plain code check (a "gate") to stop early if something looks wrong.
#
# Real world task: a recruiter screening a resume for an open job.
#   step 1 -> pull the skills out of the resume
#   step 2 -> match those skills against the job description
#   gate   -> stop if the candidate is not a match
#   step 3 -> write the interview invite email to the candidate

from pathlib import Path

import anthropic
from dotenv import load_dotenv

# read ANTHROPIC_API_KEY from the .env file sitting next to this script
load_dotenv(Path(__file__).parent / ".env")

client = anthropic.Anthropic()  # uses the key we just loaded
MODEL = "claude-haiku-5-5"


def llm(prompt):
    """Send one prompt to Claude and return the text of the reply."""
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
    )
    print("-"*50)
    print(response)
    print("-"*50)
    # the reply is a list of blocks (thinking, text, ...), we only want the text
    return "".join(block.text for block in response.content if block.type == "text")


resume = """
Ananya Rao - Bengaluru - ananya.rao@example.com

Backend developer, 4 years.

Finlo Payments (2023 - now)
- built REST APIs in Python and FastAPI for the merchant payouts service
- moved reporting queries from MySQL to PostgreSQL, cut report time from 40s to 6s
- wrote the Docker setup and the GitHub Actions pipeline for the team

Shopnest (2021 - 2023)
- maintained a Django monolith, added Redis caching to the product pages
- on-call rotation, fixed production issues on AWS (EC2, S3, RDS)

B.E. Computer Science, 2021
"""

job_description = """
Role: Senior Backend Engineer, Orders team

Must have:
- Python
- a web framework (FastAPI or Django)
- PostgreSQL
- Docker
- AWS

Nice to have:
- Kafka
- Kubernetes
"""

# step 1: get only the skills out of the resume
skills = llm(
    "List the technical skills this candidate has actually used at work, "
    "based on this resume. One skill per line, nothing else.\n\n" + resume
)
print("--- skills found in the resume ---")
print(skills)

# step 2: match the skills against the job, using the output of step 1
match_report = llm(
    "Compare this candidate's skills with the job description.\n"
    "First line of your reply must be PASS or FAIL. "
    "PASS only if the candidate has at least 4 of the must-have skills.\n"
    "Then list the matched skills and the missing skills.\n\n"
    "Candidate skills:\n" + skills + "\n\nJob description:\n" + job_description
)
print("\n--- match report ---")
print(match_report)

# gate: no point inviting someone who does not fit the role
if not match_report.strip().upper().startswith("PASS"):
    print("Candidate is not a match, no email sent.")
    raise SystemExit

# step 3: write the email, using the output of step 2
email = llm(
    "Write a short interview invite email from the recruiter to this candidate. "
    "Mention 2 or 3 of their matched skills so it does not read like a template, "
    "and ask for their availability this week for a 30 minute call. "
    "Do not mention the missing skills. Under 120 words. Reply with only the email.\n\n"
    "Resume:\n" + resume + "\n\nJob description:\n" + job_description +
    "\n\nMatch report:\n" + match_report
)
print("\n--- email to the candidate ---")
print(email)
