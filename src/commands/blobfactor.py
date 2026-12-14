import random
from datetime import datetime, timedelta, UTC
from typing import Literal, Optional

from discord import Interaction, app_commands
from discord.ext import commands

from network import fetch_kill_until, get_character_corporation, resolve_zkill_entity
from utils import slash_command_error_handler

# Default amount of days to look at per entity kind
DEFAULT_DAYS = {
    "character": 180,
    "corporation": 30,
    "alliance": 14,
}

THIRDPARTY_CORPORATION_ID = 98633005
THIRDPARTY_QUIPS = [
    "Third parties not included. They were all invited anyway.",
    "Blob factor adjusted for flexibility, versatility and adaptability.",
    "Every enemy counted here was just a third party showing up uninvited.",
    "/ˈprōtēən/ - noun: the fleet that is somehow always the third party.",
    "AD4PT: adapting to every fight by bringing one more ship than you.",
    "Results may vary depending on which hole got rolled into today.",
    "Small gang, as long as you don't count the other small gangs on grid.",
]


async def is_thirdparty(entity_id, kind):  # WTF is this!?
    if kind == "corporation":
        return entity_id == THIRDPARTY_CORPORATION_ID
    if kind == "character":
        try:
            return await get_character_corporation(entity_id) == THIRDPARTY_CORPORATION_ID
        except Exception:
            return False
    return False


class BlobfactorCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="blobfactor",
        description="Compares the fleet sizes on kills and losses of a character, corp or alliance."
    )
    @app_commands.describe(
        name="Name or ID of the character, corporation or alliance",
        kind="Only needed if the name is ambiguous (default: character, then corporation, then alliance)",
        days="How many days to look back (default: character 180, corporation 30, alliance 14)",
        alltime="Look at all kills ever, instead of the last few days (slow!)",
    )
    @slash_command_error_handler
    async def blobfactor(
            self,
            interaction: Interaction,
            name: str,
            kind: Optional[Literal["character", "corporation", "alliance"]] = None,
            days: Optional[app_commands.Range[int, 1, 3650]] = None,
            alltime: bool = False,
    ):
        try:
            entity_id, kind, name, url = await resolve_zkill_entity(name, kind)
        except ValueError:
            await interaction.followup.send(f"I'm not sure who or what {name} is.")
            return

        days = days or DEFAULT_DAYS[kind]
        until = datetime.now(UTC) - timedelta(days=days)

        if alltime:
            until = datetime(2003, 5, 6, tzinfo=UTC)  # Eve release date
            days = (datetime.now(UTC) - until).days

        friendlies = 0
        kills = 0
        async for kill in fetch_kill_until(f"{url}kills/", until):
            kills += 1
            friendlies += len(kill['attackers'])

        enemies = 0
        losses = 0
        async for loss in fetch_kill_until(f"{url}losses/", until):
            losses += 1
            enemies += len(loss['attackers'])

        if kills == 0 or losses == 0:
            await interaction.followup.send(
                f"**{name}'s last {days} days** had {kills} kills and {losses} losses, "
                f"which is not enough to calculate a blob factor."
            )
            return

        message = (
            f"**{name}'s last {days} days** (analyzed {kills} kills and {losses} losses)\n"
            f"Average Pilots on kill: {friendlies / kills:.2f}\n"
            f"Average Enemies on loss: {enemies / losses:.2f}\n"
            f"Blob Factor: {friendlies / kills * losses / enemies:.2f}"
        )

        if await is_thirdparty(entity_id, kind):
            message += f"\n*{random.choice(THIRDPARTY_QUIPS)}*"

        await interaction.followup.send(message)


async def setup(bot):
    await bot.add_cog(BlobfactorCog(bot))
