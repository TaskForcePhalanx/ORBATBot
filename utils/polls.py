"""What a `/poll` may contain — the limits Discord puts on a native poll.

Stdlib only, like every module that decides something here, so the tests can
reach it. `cogs/polls.py` builds the `discord.Poll` from what this returns.
"""

QUESTION_MAX = 300      # Discord's cap on a poll question
ANSWER_MAX = 55         # ...and on one answer
MIN_ANSWERS = 2
MAX_ANSWERS = 10
MIN_HOURS = 1
MAX_HOURS = 768         # 32 days
DEFAULT_HOURS = 24


def clean_poll(question, answers, hours):
    """Return (question, answers, hours) tidied, or raise ValueError saying why not.

    *answers* may hold None or blanks (unfilled slash-command options); they are
    dropped, so the order the member typed is kept. Repeats are refused, ignoring
    case, because two identical buttons split the votes and mean nothing.
    """
    q = (question or '').strip()
    if not q:
        raise ValueError("The poll needs a question.")
    if len(q) > QUESTION_MAX:
        raise ValueError(f"The question is {len(q)} characters; the limit is {QUESTION_MAX}.")

    kept = [a.strip() for a in answers if a and a.strip()]
    if len(kept) < MIN_ANSWERS:
        raise ValueError(f"A poll needs at least {MIN_ANSWERS} answers.")
    if len(kept) > MAX_ANSWERS:
        raise ValueError(f"A poll can have at most {MAX_ANSWERS} answers.")
    seen = set()
    for a in kept:
        if len(a) > ANSWER_MAX:
            raise ValueError(f"“{a[:20]}…” is {len(a)} characters; an answer can have {ANSWER_MAX}.")
        key = a.casefold()
        if key in seen:
            raise ValueError(f"“{a}” is listed twice.")
        seen.add(key)

    h = DEFAULT_HOURS if hours is None else hours
    if not MIN_HOURS <= h <= MAX_HOURS:
        raise ValueError(f"The duration must be between {MIN_HOURS} and {MAX_HOURS} hours.")
    return q, kept, h
