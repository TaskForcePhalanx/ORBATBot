<!-- Part of ORBATBot's documentation. The rules every session needs
     are in ../CLAUDE.md, which says when to read this file. -->

## Polls (`cogs/polls.py`, `utils/polls.py`)

`/poll question answer1 answer2 [answer3…answer10] [hours] [multiple]` posts one
of **Discord's native polls**. That was chosen over buttons of our own because
Discord counts and displays the votes, closes the poll on time and keeps it
across restarts — so there is no table, no persistent view and no loop here, and
nothing to add to the one-process list in CLAUDE.md.

- Limits live in `utils/polls.py` (`clean_poll()`, stdlib only, tested in
  `tests/test_polls.py`): question 300 characters, answer 55, 2–10 answers,
  1–768 hours (default 24), repeats refused ignoring case. They are Discord's
  own caps; the slash-command `Range`s repeat them so Discord refuses early.
- **Who may start one:** whoever holds Discord's *Create Polls* permission in
  that channel (checked on the invoking member), not a bot role — so channel
  permissions decide, as they would for a hand-made poll.
- Slash commands cannot take a list, hence `answer1`…`answer10`.
- Not built: closing a poll early or listing results from the bot; Discord's
  own UI does both.
