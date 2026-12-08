<!-- Part of ORBATBot's documentation. The rules every session needs
     are in ../CLAUDE.md, which says when to read this file. -->

## Onboarding channels (`cogs/onboarding.py`, `utils/onboarding.py`)

One private text channel per recruit, so recruits are never in the same
conversation. Settings live on the Member log page (`web/routes/logs.py`,
`onboarding_settings`, migration 11); **off until an admin turns it on**.

- **Opens** when a member is *given* the Recruit role (Discord's native
  onboarding hands it out). `should_open()` compares the roles before and after,
  so a recruit who already holds the role when the feature is switched on gets
  nothing — otherwise enabling it would open a channel for the whole queue. The
  sweep at startup therefore only ever deletes.
- **Closes** (the channel is deleted, nothing is archived) when the member
  leaves, is kicked or banned (`on_member_remove` fires for all three), or is
  given the finishing role (Cadet). `should_close()` ignores `enabled`, so
  switching the feature off does not strand channels that are already open.
- **Who sees it:** the recruit, the bot and the staff roles picked on the page;
  `@everyone` is denied. Optional category.
- `onboarding_channels` maps (guild, user) → channel so a restart can find
  them; a channel deleted by hand is forgotten (`on_guild_channel_delete`) and
  the next Recruit role makes a new one.
- Needs the members intent (`MEMBER_EVENTS=1`, for `on_member_update`) and
  **Manage Channels** for the bot. The page warns when either is missing.
- One `asyncio.Lock` serialises create/delete — part of the single-process
  assumption in CLAUDE.md.
- Tests: `tests/test_onboarding.py` holds the decisions; the Discord side is
  not testable here.
- **The first message** is the onboarding greeting if one is set, otherwise the
  Member log's welcome message (`memberlog.render_welcome()`, so `{member_count}`
  works too), otherwise the welcome default. To greet recruits only in their
  private channel an admin clears the welcome channel and DM on the Member log
  page; the two are independent settings.
