"""One private channel per recruit, for the days their onboarding takes.

Opened when a member is *given* the Recruit role (which is how Discord's own
onboarding hands it out), deleted when they leave, are kicked or banned, or are
given the finishing role (Cadet). Visible to the recruit, the bot and the staff
roles an admin picked, and to nobody else — which is the point: several
recruits are never in the same conversation.

The decisions are `utils/onboarding.py`; this file is the Discord side. It needs
the members intent (`MEMBER_EVENTS=1`) for `on_member_update` and
`on_member_remove`, and **Manage Channels** for the bot. Off until an admin
turns it on, on the Member log page.
"""
import asyncio
import logging

import discord
from discord.ext import commands

from cogs.memberlog import render_welcome
from utils import database, onboarding

log = logging.getLogger(__name__)


class OnboardingCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # One at a time: a role change and the sweep must not both create the
        # same recruit's channel.
        self._lock = asyncio.Lock()

    # -- opening ------------------------------------------------------------

    def _overwrites(self, guild: discord.Guild, member: discord.Member, staff_ids):
        talk = discord.PermissionOverwrite(view_channel=True, send_messages=True,
                                           read_message_history=True,
                                           attach_files=True, embed_links=True)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: talk,
        }
        if guild.me:
            overwrites[guild.me] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True,
                manage_permissions=True, read_message_history=True)
        for role_id in staff_ids:
            role = guild.get_role(int(role_id))
            if role:
                overwrites[role] = talk
        return overwrites

    async def open_channel(self, member: discord.Member, settings):
        """Create the recruit's channel unless a live one exists. Returns it."""
        guild = member.guild
        async with self._lock:
            known = await database.get_onboarding_channel(str(guild.id), str(member.id))
            if known and guild.get_channel(int(known)):
                return guild.get_channel(int(known))
            category = None
            if settings.get('category_id'):
                category = guild.get_channel(int(settings['category_id']))
            channel = await guild.create_text_channel(
                onboarding.channel_name(member.display_name, member.id),
                category=category,
                overwrites=self._overwrites(
                    guild, member, onboarding.parse_ids(settings.get('staff_role_ids'))),
                topic=f'Private onboarding for {member} ({member.id}). '
                      'Removed when onboarding is finished or they leave.',
                reason=f'Onboarding for {member}',
            )
            await database.save_onboarding_channel(
                str(guild.id), str(member.id), str(channel.id))
        if (settings.get('greeting') or '').strip():
            text = onboarding.render_greeting(
                settings.get('greeting'), member.mention, member.display_name, guild.name)
        else:
            # No text of its own: use the Member log's welcome message, so the
            # greeting an admin already wrote simply moves into this channel.
            log_settings = await database.get_log_settings(str(guild.id))
            text = render_welcome(
                (log_settings.get('welcome_message') if log_settings else '') or '', member)
        await channel.send(text, allowed_mentions=discord.AllowedMentions(
            users=[member], roles=False, everyone=False))
        return channel

    # -- closing ------------------------------------------------------------

    async def close_channel(self, guild: discord.Guild, user_id: str, reason: str):
        """Delete the channel and forget it. Safe when it is already gone."""
        async with self._lock:
            known = await database.get_onboarding_channel(str(guild.id), str(user_id))
            if not known:
                return False
            channel = guild.get_channel(int(known))
            if channel:
                try:
                    await channel.delete(reason=reason)
                except discord.NotFound:
                    pass
            await database.delete_onboarding_channel(str(guild.id), str(user_id))
            return True

    async def sweep(self, guild: discord.Guild):
        """Remove channels whose recruit is gone or finished while the bot was
        not looking. It never opens one — see `onboarding.should_open`."""
        settings = await database.get_onboarding_settings(str(guild.id))
        for row in await database.list_onboarding_channels(str(guild.id)):
            user_id = row['user_id']
            if not guild.get_channel(int(row['channel_id'])):
                await database.delete_onboarding_channel(str(guild.id), user_id)
                continue
            member = guild.get_member(int(user_id))
            if member is None:
                try:
                    member = await guild.fetch_member(int(user_id))
                except discord.NotFound:
                    await self.close_channel(guild, user_id, 'Onboarding: member left')
                    continue
                except discord.HTTPException:
                    continue
            if onboarding.should_close(settings, {str(r.id) for r in member.roles}):
                await self.close_channel(guild, user_id, 'Onboarding finished')

    # -- listeners ----------------------------------------------------------

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            try:
                await self.sweep(guild)
            except Exception as e:
                log.exception(f'❌ onboarding sweep failed in {guild.id}: {e}')

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.roles == after.roles:
            return
        try:
            settings = await database.get_onboarding_settings(str(after.guild.id))
            if not settings:
                return
            before_ids = {str(r.id) for r in before.roles}
            after_ids = {str(r.id) for r in after.roles}
            if onboarding.should_close(settings, after_ids):
                await self.close_channel(after.guild, str(after.id), 'Onboarding finished')
            elif onboarding.should_open(settings, before_ids, after_ids):
                await self.open_channel(after, settings)
        except discord.Forbidden:
            log.warning(f'onboarding: no permission to manage channels in {after.guild.id} '
                        '(the bot needs Manage Channels)')
        except Exception as e:
            log.exception(f'❌ onboarding on_member_update failed: {e}')

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """A leave, a kick and a ban alike — all end the onboarding."""
        try:
            await self.close_channel(member.guild, str(member.id), 'Onboarding: member left')
        except Exception as e:
            log.exception(f'❌ onboarding on_member_remove failed: {e}')

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        """Somebody deleted it by hand: forget the row so a later Recruit role
        makes a new one."""
        try:
            for row in await database.list_onboarding_channels(str(channel.guild.id)):
                if row['channel_id'] == str(channel.id):
                    await database.delete_onboarding_channel(
                        str(channel.guild.id), row['user_id'])
        except Exception as e:
            log.exception(f'❌ onboarding on_guild_channel_delete failed: {e}')


async def setup(bot: commands.Bot):
    await bot.add_cog(OnboardingCog(bot))
