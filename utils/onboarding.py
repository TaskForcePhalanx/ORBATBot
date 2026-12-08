"""Private onboarding channels: the rules, with no Discord and no database.

**Stdlib only**, so `tests/test_onboarding.py` can hold the decisions. The cog
(`cogs/onboarding.py`) reads roles off a `discord.Member` and asks these.

One channel per recruit, opened when they are given the Recruit role and
removed when they leave, are kicked or banned, or are given the finishing role
(Cadet). Nothing here knows about Discord's types: roles arrive as sets of ids
(strings) and the settings as a plain mapping.
"""
import re

PLACEHOLDERS = ('member', 'name', 'server')

DEFAULT_GREETING = (
    'Welcome to {server}, {member}! This private channel is for you and our '
    'recruiting staff. Ask anything here; it is removed once your onboarding '
    'is finished.'
)


def role_set(values) -> set:
    """Role ids as strings, whatever they arrived as."""
    return {str(v) for v in values if str(v).strip()}


def parse_ids(text) -> list:
    """The digits-only ids in a comma/space separated string, order kept."""
    seen, out = set(), []
    for token in re.split(r'[\s,]+', text or ''):
        if token.isdigit() and token not in seen:
            seen.add(token)
            out.append(token)
    return out


def is_ready(settings) -> bool:
    """Switched on and told which role starts it."""
    return bool(settings and settings.get('enabled') and settings.get('recruit_role_id'))


def should_open(settings, before_roles, after_roles) -> bool:
    """True when this role change is *gaining* the Recruit role.

    Gaining, not holding: a recruit who already has the role when the feature
    is switched on gets no channel, or turning it on would open one for
    everybody currently in the queue.
    """
    if not is_ready(settings):
        return False
    recruit = str(settings['recruit_role_id'])
    return recruit not in role_set(before_roles) and recruit in role_set(after_roles)


def should_close(settings, roles) -> bool:
    """True when a member holding *roles* is done with onboarding."""
    done = settings and settings.get('done_role_id')
    return bool(done) and str(done) in role_set(roles)


def channel_name(display_name: str, user_id) -> str:
    """`onboarding-<name>`, in the shape Discord accepts for a text channel.

    Lower case, letters and digits and single hyphens, at most 100 characters.
    A name with nothing usable in it (all emoji, say) falls back to the end of
    the user id, which is unique and never empty.
    """
    slug = re.sub(r'[^a-z0-9]+', '-', (display_name or '').lower()).strip('-')[:60]
    if not slug:
        slug = str(user_id)[-6:] or 'recruit'
    return f'onboarding-{slug}'


def render_greeting(template, member_mention: str, name: str, server: str) -> str:
    """One literal replace per placeholder; the template is typed text, not a
    format string, so a stray brace stays harmless."""
    text = (template or '').strip() or DEFAULT_GREETING
    for key, value in (('member', member_mention), ('name', name), ('server', server)):
        text = text.replace('{' + key + '}', value)
    return text[:2000]
