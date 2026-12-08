"""The member log and the welcome message.

Moved out of web/app.py unchanged — see register().
"""
from cogs.memberlog import DEFAULT_WELCOME_TEMPLATE, WELCOME_PLACEHOLDERS
from fastapi import Request
from fastapi.responses import HTMLResponse
from utils import database, onboarding
from web import auth, invites as invite_service
from web.guilds import mentionable_roles, postable_channels

def register(app, d):
    """Add this feature's routes to the app.

    `d` is the namespace web/app.py builds: the bot, the config and
    the request plumbing every page shares. Rebinding them here is
    what lets every route below stay exactly as it was written.
    """
    bot = d.bot
    render = d.render
    redirect = d.redirect
    guild_context = d.guild_context
    require_admin = d.require_admin

    # -- member logging -----------------------------------------------------

    @app.get('/g/{guild_id}/logs', response_class=HTMLResponse)
    async def log_settings(request: Request, guild_id: str, saved: bool = False):
        context = await guild_context(request, guild_id)
        require_admin(context)
        guild = context['guild']
        perms = guild.me.guild_permissions if guild.me else None
        ob = await database.get_onboarding_settings(str(guild_id))
        return render(request, 'logs.html', {
            **context,
            'settings': await database.get_log_settings(str(guild_id)),
            'channels': postable_channels(guild),
            'member_events': bool(bot.intents.members),
            'can_read_audit': bool(perms and perms.view_audit_log),
            'welcome_placeholders': WELCOME_PLACEHOLDERS,
            'onboarding': ob,
            'onboarding_staff': set(onboarding.parse_ids(ob.get('staff_role_ids') if ob else '')),
            'onboarding_default': onboarding.DEFAULT_GREETING,
            'onboarding_placeholders': onboarding.PLACEHOLDERS,
            'roles': mentionable_roles(guild),
            'categories': guild.categories,
            'can_manage_channels': bool(perms and perms.manage_channels),
            'welcome_default_template': DEFAULT_WELCOME_TEMPLATE,
            **await invite_service.overview(guild),
        })

    @app.post('/g/{guild_id}/logs')
    async def save_log_settings(request: Request, guild_id: str):
        context = await guild_context(request, guild_id)
        require_admin(context)
        form = await request.form()
        auth.check_csrf(context['session'], form.get('csrf'))

        channel_id = (form.get('channel_id') or '').strip()
        postable_ids = [str(c.id) for c in postable_channels(context['guild'])]
        if channel_id and channel_id not in postable_ids:
            return redirect(request, f"/g/{guild_id}/logs", 'warn',
                            "I can't post in that channel — pick another one.")

        welcome_channel_id = (form.get('welcome_channel_id') or '').strip()
        if welcome_channel_id and welcome_channel_id not in postable_ids:
            return redirect(request, f"/g/{guild_id}/logs", 'warn',
                            "I can't post in that welcome channel — pick another one.")

        await database.save_log_settings(str(guild_id), {
            'channel_id': channel_id or None,
            **{f'log_{kind}': 1 if form.get(f'log_{kind}') else 0
               for kind in ('join', 'leave', 'kick', 'ban', 'unban')},
            'track_invites': 1 if form.get('track_invites') else 0,
            'welcome_channel_id': welcome_channel_id or None,
            'welcome_message': (form.get('welcome_message') or '').strip()[:1000] or None,
            'welcome_dm': 1 if form.get('welcome_dm') else 0,
        })
        return redirect(request, f"/g/{guild_id}/logs", 'ok',
                        'Logging settings saved.' if channel_id else
                        'Logging is off — no channel is selected.')

    @app.post('/g/{guild_id}/logs/invites')
    async def save_invite_labels(request: Request, guild_id: str):
        context = await guild_context(request, guild_id)
        require_admin(context)
        form = await request.form()
        auth.check_csrf(context['session'], form.get('csrf'))

        labels, remove = invite_service.read_form(form)
        await database.save_invite_labels(str(guild_id), labels, remove)
        return redirect(request, f"/g/{guild_id}/logs", 'ok',
                        f"Saved {len(labels)} invite label(s).")

    @app.post('/g/{guild_id}/logs/onboarding')
    async def save_onboarding(request: Request, guild_id: str):
        context = await guild_context(request, guild_id)
        require_admin(context)
        form = await request.form()
        auth.check_csrf(context['session'], form.get('csrf'))
        guild = context['guild']
        back = f"/g/{guild_id}/logs"

        role_ids = {str(r.id) for r in guild.roles}
        recruit = (form.get('recruit_role_id') or '').strip()
        done = (form.get('done_role_id') or '').strip()
        category = (form.get('category_id') or '').strip()
        staff = [r for r in form.getlist('staff_role_id') if r in role_ids]
        enabled = 1 if form.get('enabled') else 0
        if recruit and recruit not in role_ids or done and done not in role_ids:
            return redirect(request, back, 'warn', "That role doesn't exist — pick another.")
        if category and category not in {str(c.id) for c in guild.categories}:
            return redirect(request, back, 'warn', "That category doesn't exist — pick another.")
        if enabled and not recruit:
            return redirect(request, back, 'warn',
                            'Pick the Recruit role first — it is what opens a channel.')
        if enabled and recruit == done:
            return redirect(request, back, 'warn',
                            'The Recruit role and the finishing role must differ.')

        await database.save_onboarding_settings(str(guild_id), {
            'enabled': bool(enabled),
            'recruit_role_id': recruit or None,
            'done_role_id': done or None,
            'category_id': category or None,
            'staff_role_ids': ' '.join(staff),
            'greeting': (form.get('greeting') or '').strip()[:1000],
        })
        return redirect(request, back, 'ok',
                        'Onboarding channels are on.' if enabled else
                        'Onboarding settings saved — channels are off.')
