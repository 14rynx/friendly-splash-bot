import logging
import os

import discord
from discord.ext import commands

# Only slash commands are used, so no privileged intents (like message content) are needed
intent = discord.Intents.default()

# Configure the logger
logger = logging.getLogger('discord.main')
logger.setLevel(logging.INFO)

extensions = [
    "commands.abyssal_damage_mods",
    "commands.implants",
    "commands.killbucket",
    "commands.blobfactor",
    "commands.corp",
    # "commands.heat", # Deactivated due to needing explanation / rework
    # "commands.rolling", # Deactivated due to np-hard and no good limits
    "commands.abyssal_anything",
]


class FriendlySplashBot(commands.Bot):
    async def setup_hook(self):
        # Load extensions inside the bot's own event loop
        for extension in extensions:
            await self.load_extension(extension)

        try:
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} slash commands.")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")


# No prefix commands exist anymore, so the prefix is only a formality and the default !help is removed
bot = FriendlySplashBot(command_prefix=commands.when_mentioned, intents=intent, help_command=None)


@bot.event
async def on_ready():
    logger.info(f"Logged in as {bot.user} in {len(bot.guilds)} guilds.")


if __name__ == "__main__":
    bot.run(os.environ["DISCORD_TOKEN"])
