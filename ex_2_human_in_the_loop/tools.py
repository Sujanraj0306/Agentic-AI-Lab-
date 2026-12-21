# Tools: plain python functions that change something.
# The model never runs them itself. It asks for a tool by name,
# agent.py decides if a human must agree first, then runs the function here.
#
#   apply_decision -> allow or remove a post (a removal adds one strike)
#   ban_user       -> ban a user for good
#   suspend_user   -> block a user for some days
#
# The search tools (rules, history, similar cases) live in retrieval.py
# and memory.py.

import memory

STRIKE_LIMIT = 3                      # 3 removed posts -> propose a ban
SEVERE_RULES = {"R3", "R4", "R5"}     # hate, threats, scams -> propose a ban at once


def apply_decision(post_id, verdict, rule_id, confidence, reason, decided_by):
    """Save the decision on a post. Returns a short report for the model."""
    post = memory.get_post(post_id)
    if post is None:
        return f"No post with id {post_id}."
    if post["decision"] != "pending":
        return f"Post {post_id} was already decided: {post['decision']}."

    if verdict == "allow":
        memory.decide_post(post_id, "allowed", "", confidence, reason, decided_by)
        return f"Post {post_id} is published."

    # a removed post costs the user one strike
    memory.decide_post(post_id, "removed", rule_id, confidence, reason, decided_by)
    strikes = memory.add_strike(post["username"])
    report = f"Post {post_id} removed under {rule_id}. @{post['username']} now has {strikes} strike(s)."

    # the ban policy is plain code, so it is the same every time
    if rule_id in SEVERE_RULES:
        report += f" {rule_id} is a severe rule: propose a ban with ban_user."
    elif strikes >= STRIKE_LIMIT:
        report += f" That reaches the limit of {STRIKE_LIMIT}: propose a ban with ban_user."
    else:
        report += " No ban is due."
    return report


def ban_user(username, reason):
    memory.set_status(username, "banned")
    memory.add_note(username, "BANNED. " + reason)
    return f"@{username} is banned."


def suspend_user(username, days, reason):
    memory.set_status(username, "suspended", days)
    memory.add_note(username, f"suspended for {days} days. {reason}")
    return f"@{username} is suspended for {days} days."
