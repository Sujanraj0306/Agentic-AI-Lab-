# Workflow 3: Parallelization
#
# Several LLM calls run at the same time and we combine the results
# in code. Two common flavours:
#   sectioning -> split the job into independent parts (used here)
#   voting     -> run the same prompt a few times and compare answers
#
# Real world task: a freelancer checking a client contract before signing.
# Three reviewers read it at once, each caring about one thing only:
# payment, ownership of the work, and how the contract can end.

from concurrent.futures import ThreadPoolExecutor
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


contract = '''
Freelance Design Agreement between Brightleaf Foods (Client) and the Designer.

1. The Designer will redesign the Client's mobile app, about 25 screens.
2. Fee is 1,20,000 rupees, paid in full within 90 days after the Client
   approves the final designs. No advance is paid.
3. The Client may ask for unlimited revisions until satisfied.
4. All work, including drafts and unused concepts, belongs to the Client
   from the moment it is created. The Designer may not show it in a portfolio.
5. The Client may end this agreement at any time without notice. In that
   case no fee is owed for work that is not yet approved.
6. The Designer must give 60 days written notice to end this agreement.
'''

# each reviewer gets the same contract but a different focus
focuses = {
    "payment": "Look only at the money: amount, when it is paid, advance, revisions.",
    "ownership": "Look only at who owns the work and what the designer may do with it.",
    "termination": "Look only at how each side can end the contract and what happens then.",
}


def review(focus):
    return llm(
        "You are reviewing a contract for the freelancer who has to sign it. "
        + focuses[focus] + " "
        "Give at most 3 short bullet points on what is risky and what to ask for "
        "instead. If you find nothing, say so.\n\n" + contract
    )


# run the three reviews at the same time instead of one after another.
# the calls are just waiting on the network, so threads are enough.
with ThreadPoolExecutor() as pool:
    results = list(pool.map(review, focuses))

# combine the results in plain code, no extra LLM call needed
for focus, result in zip(focuses, results):
    print("\n===", focus.upper(), "===")
    print(result)
