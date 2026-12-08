"""Polls — `/poll`.

Uses Discord's own polls rather than buttons of ours: Discord counts and shows
the votes, closes the poll on time, and it survives restarts with no table, no
persistent view and no reminder loop here. The bot only posts it.
"""

import logging
from datetime import timedelta
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from utils.polls import (
    ANSWER_MAX, DEFAULT_HOURS, MAX_HOURS, MIN_HOURS, QUESTION_MAX, clean_poll,
)

log = logging.getLogger(__name__)


class PollsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name='poll', description='Start a poll with several answers')
    @app_commands.guild_only()
    @app_commands.describe(
        question='What to ask',
        answer1='First answer',
        answer2='Second answer',
        answer3='Third answer', answer4='Fourth answer', answer5='Fifth answer',
        answer6='Sixth answer', answer7='Seventh answer', answer8='Eighth answer',
        answer9='Ninth answer', answer10='Tenth answer',
        hours=f'How long it runs, {MIN_HOURS}–{MAX_HOURS} hours (default {DEFAULT_HOURS})',
        multiple='Let people pick more than one answer',
    )
    async def poll(
        self, interaction: discord.Interaction,
        question: app_commands.Range[str, 1, QUESTION_MAX],
        answer1: app_commands.Range[str, 1, ANSWER_MAX],
        answer2: app_commands.Range[str, 1, ANSWER_MAX],
        answer3: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer4: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer5: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer6: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer7: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer8: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer9: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        answer10: Optional[app_commands.Range[str, 1, ANSWER_MAX]] = None,
        hours: Optional[app_commands.Range[int, MIN_HOURS, MAX_HOURS]] = None,
        multiple: bool = False,
    ):
        # Starting a poll needs the same channel permission Discord asks of anyone.
        perms = interaction.channel.permissions_for(interaction.user)
        if not perms.send_polls:
            await interaction.response.send_message(
                "You don't have permission to create polls in this channel.", ephemeral=True)
            return
        try:
            q, answers, h = clean_poll(question, [
                answer1, answer2, answer3, answer4, answer5,
                answer6, answer7, answer8, answer9, answer10], hours)
        except ValueError as e:
            await interaction.response.send_message(str(e), ephemeral=True)
            return

        poll = discord.Poll(question=q, duration=timedelta(hours=h), multiple=multiple)
        for a in answers:
            poll.add_answer(text=a)
        try:
            await interaction.response.send_message(poll=poll)
        except discord.HTTPException as e:
            log.warning("Could not post a poll in %s: %s", interaction.channel_id, e)
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "I couldn't post the poll here. Check that I may send polls in this channel.",
                    ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(PollsCog(bot))
