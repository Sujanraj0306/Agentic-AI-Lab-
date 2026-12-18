# Workflow 5: Evaluator-Optimizer
#
# One call writes something, a second call judges it against clear rules.
# If it fails, the feedback goes back to the writer and it tries again.
# The loop ends when the evaluator is happy or we run out of tries.
#
# Real world task: a restaurant replying in public to a 1 star review
# on a food delivery app.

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


review = (
    "1 star. Ordered a paneer biryani for 349 rupees, it came 70 minutes late, "
    "cold, and the raita was missing. Called the restaurant twice, nobody picked up. "
    "Never ordering again. - Karthik"
)

# what the restaurant has decided to do about it
decision = "Full refund of 349 rupees within 24 hours. Support number is 044-5550-0142."

# the rules the evaluator checks. the writer sees them too.
rules = """
1. Under 60 words.
2. Apologises for the late delivery, the cold food and the missing raita.
3. Mentions the 349 rupee refund and the 24 hour time.
4. Does not blame the delivery partner, the traffic or the customer.
5. Ends with the support number.
"""

MAX_TRIES = 3
feedback = ""
reply = ""

for attempt in range(1, MAX_TRIES + 1):
    # generator: write it (or rewrite it using the last feedback)
    prompt = (
        "Write the restaurant's public reply to this customer review.\n\n"
        "Review: " + review + "\n\nWhat we will do: " + decision + "\n\nRules:" + rules
    )
    if feedback:
        prompt += (
            "\nYour previous attempt:\n" + reply +
            "\n\nIt was rejected for this reason:\n" + feedback +
            "\n\nWrite an improved version."
        )
    prompt += "\nReply with only the reply text."
    print("-"*100)
    print("Prompt:", prompt)
    print("-"*100)
    reply = llm(prompt)
    print("\n--- attempt", attempt, "---")
    print(reply)

    # evaluator: a separate call that only judges, it does not rewrite
    verdict = llm(
        "Check this reply to a customer review against the rules.\n\n"
        "Review: " + review + "\n\n"
        "Rules:" + rules + "\nReply:\n" + reply + "\n\n"
        "First line of your reply must be PASS or FAIL. "
        "If FAIL, say on the next lines which rules are broken and how to fix them."
    )
    print("evaluator:", verdict)

    if verdict.strip().upper().startswith("PASS"):
        print("\nAccepted after", attempt, "attempt(s).")
        break

    # keep the feedback for the next round
    feedback = verdict
else:
    # the loop finished without a PASS
    print("\nStill failing after", MAX_TRIES, "tries, using the last version.")
