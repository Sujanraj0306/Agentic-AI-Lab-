# Retrieval: find the right facts before deciding.
#
# Two searches:
#   search_rules       -> which community rules (rules.txt) fit this post
#   find_similar_cases -> earlier posts that looked like this one, and what
#                         was decided on them
#
# No vector database, no embeddings. Every rule or old post gets a score:
# how many words it shares with the new post. Highest score first.

from pathlib import Path

import memory

RULES_FILE = Path(__file__).parent / "rules.txt"

# every paragraph in rules.txt is one rule
RULES = RULES_FILE.read_text().strip().split("\n\n")

# words that appear everywhere, so they do not help matching
STOP_WORDS = {
    "a", "an", "the", "for", "with", "and", "or", "of", "to", "in", "on", "is", "it",
    "i", "we", "our", "my", "me", "you", "your", "do", "does", "can", "will", "how",
    "what", "this", "that", "be", "if", "from", "are", "am", "not", "no", "so", "at",
    "post", "user", "person", "people", "about", "someone",
}


def words(text):
    """Split text into a set of simple lowercase words.
    'Insults!' becomes 'insult' so plural and singular still match."""
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    result = set()
    for word in cleaned.split():
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        if word not in STOP_WORDS:
            result.add(word)
    return result


def search_rules(query, top_k=3):
    """Return the rules that best match the query."""
    query_words = words(query)
    scored = []
    for rule in RULES:
        score = len(query_words & words(rule))
        if score > 0:
            scored.append((score, rule))
    scored.sort(key=lambda pair: -pair[0])
    best = [rule for score, rule in scored[:top_k]]
    return "\n\n".join(best) if best else "No rule matches. Try other words."


def find_similar_cases(post_text, top_k=3):
    """Return earlier decided posts that share at least 2 words with this one."""
    post_words = words(post_text)
    scored = []
    for case in memory.decided_posts():
        score = len(post_words & words(case["text"]))
        if score >= 2:
            scored.append((score, case))
    scored.sort(key=lambda pair: -pair[0])

    lines = []
    for score, case in scored[:top_k]:
        lines.append(f"\"{case['text']}\" -> {case['decision']} {case['rule_id']} "
                     f"by {case['decided_by']}. Reason: {case['reason']}")
    return "\n".join(lines) if lines else "No similar earlier cases."
