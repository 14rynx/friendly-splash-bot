import asyncio
from datetime import datetime, timedelta, UTC

from discord import Interaction, app_commands
from discord.ext import commands

from network import (
    fetch_kill_until, get_character_corporation, get_corp_member_count, get_corp_name, parse_kill_time,
    resolve_zkill_entity,
)
from utils import slash_command_error_handler

NANO_TYPE_IDS = {1242, 14127, 2603, 2605, 15813, 21500, 5599}  # All types of Nanofiber Internal Structure
POLYCARBON_TYPE_IDS = {31177, 31183, 31179, 31185, 26070, 26312}  # All types of Polycarbons


async def safe_character_corporation(character_id):
    try:
        return await get_character_corporation(character_id)
    except ValueError:
        # Deleted / biomassed characters
        return None


async def get_corp_statistics(corporation_id, url):
    days = 30
    until = datetime.now(UTC) - timedelta(days=days)

    # Gather Data from API
    kills = [k async for k in fetch_kill_until(f"{url}kills/", until)]
    losses = [k async for k in fetch_kill_until(f"{url}losses/", until)]

    # Count Friendlies
    friendlies = sum(len(kill['attackers']) for kill in kills)
    avg_friendlies = friendlies / len(kills) if kills else 1

    # Count Enemies
    enemies = sum(len(loss['attackers']) for loss in losses)
    avg_enemies = enemies / len(losses) if losses else 1

    # Count Nanos / Polys
    nanos = 0
    for loss in losses:
        for item in loss['victim'].get('items', []):
            if item["item_type_id"] in NANO_TYPE_IDS | POLYCARBON_TYPE_IDS:
                nanos += 1
    avg_nanos = nanos / len(losses) if losses else 0

    # Count on how many different days there was activity in each hour of the day
    hour_map = {}
    for item in kills + losses:
        date = parse_kill_time(item)
        hour_map.setdefault(date.hour, set()).add(date.date())

    # Filter for active hours
    activity = [len(hour_map.get(hour, [])) for hour in range(24)]

    # Do one convolutional pass to for smoothing
    activity = [
        activity[hour - 2] + 2 * activity[hour - 1] + 3 * activity[hour] + 2 * activity[hour - 23] + activity[hour - 22]
        for hour in range(24)]
    th = sum(activity) / 18
    hours = [x for x, a in enumerate(activity) if a > th]

    # Group Active Hours
    start = 0
    on = False
    zones = []
    for x in range(25):
        if x in hours and not on:
            start = x
            on = True
        elif x not in hours and on:
            zones.append([start, x - 1])
            on = False

    # Connect 23-0
    if zones and zones[0][0] == 0 and zones[-1][1] == 23:
        zones[0][0] = zones[-1][0]
        zones.pop()

    # Build Timezone string representation
    timezone_string = ""
    for z in zones:
        if z[0] == z[1]:
            timezone_string += f"[{z[0]}]"
        elif z[0] < z[1]:
            timezone_string += f"[{z[0]}-{z[1]}]"
        else:
            timezone_string += f"[{z[0]}->{z[1]}]"

    if timezone_string == "":
        timezone_string = "[ANY]"

    # Build list of active characters
    character_set = set()
    for kill in kills:
        for attacker in kill["attackers"]:
            if "character_id" in attacker:
                character_set.add(attacker["character_id"])

    for loss in losses:
        if "character_id" in loss['victim']:
            character_set.add(loss['victim']["character_id"])

    # Count characters that are in this corp
    character_corps = await asyncio.gather(*[safe_character_corporation(c) for c in character_set])
    active_characters = sum(1 for c in character_corps if c == corporation_id)

    name, total_characters = await asyncio.gather(
        get_corp_name(corporation_id), get_corp_member_count(corporation_id)
    )

    return (
        f"**{name}'s last {days} Days**\n"
        f"Timezone: {timezone_string}\n"
        f"Active Characters: {active_characters}/{total_characters}\n"
        f"Average Nanos on Ships: {avg_nanos:.2f}\n"
        f"Average Fleet Size on Killmail: {avg_friendlies:.2f}\n"
        f"Average Enemy Fleet Size on Killmail: {avg_enemies:.2f}\n"
        f"Blob Factor: {avg_friendlies / avg_enemies:.2f}"
    )


class CorpCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="corp",
        description="Shows timezone, activity and fleet size statistics of a corporation over the last 30 days."
    )
    @app_commands.describe(name="Name or ID of the corporation")
    @slash_command_error_handler
    async def corp(self, interaction: Interaction, name: str):
        try:
            corporation_id, _, _, url = await resolve_zkill_entity(name, "corporation")
        except ValueError:
            await interaction.followup.send(f"I'm not sure which corporation {name} is.")
            return

        await interaction.followup.send(await get_corp_statistics(corporation_id, url))


async def setup(bot):
    await bot.add_cog(CorpCog(bot))
