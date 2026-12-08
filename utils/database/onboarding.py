"""Settings and open channels for the private onboarding channels.

The rules are in [docs/onboarding.md](../../docs/onboarding.md).
"""
from .core import (get_pool)

_COLUMNS = ('enabled', 'recruit_role_id', 'done_role_id', 'category_id',
            'staff_role_ids', 'greeting')


async def get_onboarding_settings(guild_id: str):
    pool = await get_pool()
    async with pool.acquire() as db:
        return await db.fetchrow(
            'SELECT * FROM onboarding_settings WHERE guild_id = $1', guild_id)


async def save_onboarding_settings(guild_id: str, values: dict):
    columns = [c for c in _COLUMNS if c in values]
    if not columns:
        return
    updates = ', '.join(f'{c} = EXCLUDED.{c}' for c in columns)
    placeholders = ', '.join(f'${i}' for i in range(2, 2 + len(columns)))
    pool = await get_pool()
    async with pool.acquire() as db:
        await db.execute(
            f'''INSERT INTO onboarding_settings (guild_id, {', '.join(columns)})
                VALUES ($1, {placeholders})
                ON CONFLICT (guild_id) DO UPDATE SET {updates}''',
            guild_id, *[values[c] for c in columns])


async def get_onboarding_channel(guild_id: str, user_id: str):
    pool = await get_pool()
    async with pool.acquire() as db:
        return await db.fetchval(
            'SELECT channel_id FROM onboarding_channels '
            'WHERE guild_id = $1 AND user_id = $2', guild_id, user_id)


async def list_onboarding_channels(guild_id: str) -> list:
    pool = await get_pool()
    async with pool.acquire() as db:
        return await db.fetch(
            'SELECT user_id, channel_id FROM onboarding_channels WHERE guild_id = $1',
            guild_id)


async def save_onboarding_channel(guild_id: str, user_id: str, channel_id: str):
    pool = await get_pool()
    async with pool.acquire() as db:
        await db.execute(
            '''INSERT INTO onboarding_channels (guild_id, user_id, channel_id)
               VALUES ($1, $2, $3)
               ON CONFLICT (guild_id, user_id) DO UPDATE SET channel_id = EXCLUDED.channel_id''',
            guild_id, user_id, channel_id)


async def delete_onboarding_channel(guild_id: str, user_id: str):
    pool = await get_pool()
    async with pool.acquire() as db:
        await db.execute(
            'DELETE FROM onboarding_channels WHERE guild_id = $1 AND user_id = $2',
            guild_id, user_id)
