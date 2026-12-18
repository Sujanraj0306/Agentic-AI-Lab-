# Workflow 2: Routing
#
# First call looks at the input and decides what kind it is.
# Then we send it to the prompt that is built for that kind.
# Each route can have its own instructions, so none of them
# has to be good at everything.
#
# Real world task: a bank sorting the messages customers send in the app.
#   router -> fraud / loan / account
#   then the matching desk prompt writes the reply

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
    # the reply is a list of blocks (thinking, text, ...), we only want the text
    return "".join(block.text for block in response.content if block.type == "text")


# one specialist prompt per route
routes = {
    "fraud": "You work on a bank's fraud desk. Treat it as urgent. Tell the customer "
             "to block the card in the app right now, say the case goes to the fraud "
             "team today, and never ask for a PIN, OTP or full card number.",
    "loan": "You are a bank loan advisor. Explain eligibility, documents needed and "
            "the next step. Do not promise approval or quote an exact interest rate.",
    "account": "You are a friendly bank support agent for everyday account questions. "
               "Answer briefly and give the exact steps inside the app.",
}


def route(message):
    """Ask the model which route this message belongs to."""
    answer = llm(
        "Classify this bank customer message as one of: fraud, loan, account. "
        "Reply with only that one word.\n\nMessage: " + message
    )
    category = answer.strip().lower()
    # if the model says something unexpected, fall back to the account route
    if category not in routes:
        category = "account"
    return category


def handle(message):
    category = route(message)
    print("routed to:", category)
    return llm(routes[category] + "\n\nReply to this customer message:\n" + message)


messages = [
    "There is a 18,500 rupee payment to an online store on my card that I never made!",
    "I want a home loan of 40 lakhs. I am salaried, what do I need to apply?",
    "How do I change the mobile number linked to my savings account?",
]

for message in messages:
    print("\nMESSAGE:", message)
    print(handle(message))
