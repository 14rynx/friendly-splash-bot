import random
from datetime import datetime, timedelta, UTC
from io import BytesIO
from typing import Literal, Optional

import discord
from discord import Interaction, app_commands
from discord.ext import commands
from matplotlib.figure import Figure

from network import fetch_kill_until, resolve_zkill_entity
from utils import slash_command_error_handler


def start_phrase_generator(group):
    if not group:
        return random.choice([
            'You are probably a filthy blobber, we\'ll see.',
            'Small gang best gang.', 'Backpacks dont\'t count.',
            'Strix Ryden #2!',
            'I miss offgrid links.',
            'You and 4 alts is BARELY solo.',
            'Damn Pyfa warriors'
        ])
    else:
        return random.choice([
            'You are probably all filthy blobbers, we\'ll see.',
            'Small gang best gang.', 'Backpacks dont\'t count.',
            'Strix Ryden #2!',
            'We miss offgrid links',
            '9 dudes with 5 alts is barely less than ten',
            'Pyfa Warrior Alliance Please Ignore'
        ])


def character_solo_generator(name):
    return f' **{name} - You don\'t have many friends do you?**'


def character_smallgang_generator(name):
    return random.choice([
        f'Did you wear your mouse out clicking in space?\n**{name} - You\'re an elitist nano prick**',
        f'What\'s an anchor and why do I need one?\n**{name} - You\'re an elitist nano prick**',
        f'We don\'t need no stinking FC.\n**{name} - You\'re an elitist nano prick**',
        f'Kitey nano bitch.\n**{name} - You\'re an elitist nano prick**',
        f'How many backpacks do you lose?\n**{name} - You\'re an elitist nano prick**',
        f'Wormholer BTW\n**{name} - You\'re an elitist nano prick**',
        f'Don\'t forget your HG snake pod\n**{name} - You\'re an elitist nano prick**',
        f'You\'d be even more elite with some purple on that ship.\n**{name} - You\'re an elitist nano prick**'
    ])


def character_blobber_generator(name):
    return random.choice([
        f'FC when do I hit F1?\n**{name} - You\'re a blobber**',
        f'FC can I bring my drake?\n**{name} - You\'re a blobber**',
        f'Who is the anchor?\n**{name} - You\'re a blobber**',
        f'How\'s that blue donut treating you?\n**{name} - You\'re a blobber**',
        f'You must be part of some nullsec alliance.\n**{name} - You\'re a blobber**',
        f'You\'ve never heard of a nanofiber have you.\n**{name} - You\'re a blobber**',
        f'My sky marshall said stay docked.\n**{name} - You\'re a blobber**',
        f'I bet you\'ve got the record in your alliance for station spin counter though! \n**{name} - You\'re a blobber**'
    ])


def character_midgang_generator(name):
    return random.choice([
        f'You should probably listen to <10 instead of TiS.\n**{name} - Almost...still not cool enough to be elitist**',
        f'Well you tried, but you should try harder.\n**{name} - Almost...still not cool enough to be elitist**',
        f'Guess you must be a response fleet whore\n**{name} - Almost...still not cool enough to be elitist**',
        f'Probably an input broadcaster.\n**{name} - Almost...still not cool enough to be elitist**',
        f'So you, your five friends each with 3 alts. Got it.\n**{name} - Almost...still not cool enough to be elitist**'
    ])


def character_activity_generator(name, kill_buckets, requirement):
    if sum(kill_buckets.values()) < requirement:
        return f"\n And you don\'t undock much, do you?"
    return ""


def group_solo_generator(name):
    return f' **{name} - Duh, do you all play for your own?**'


def group_smallgang_generator(name):
    return random.choice([
        f'Does your group do Mouse SRP?\n**{name} - You\'re all elitist nano pricks**',
        f'What\'s an anchor and why do I need one?\n**{name} - You\'re all elitist nano pricks**',
        f'We don\'t need no stinking FC.\n**{name} - You\'re all elitist nano pricks**',
        f'This is a battlefield, not a drag race!\n**{name} - You\'re all elitist nano pricks**',
        f'How many backpacks do you lose?\n**{name} - You\'re all elitist nano pricks**',
        f'Keepstar anchored - Vonhole invited\n**{name} - You\'re all elitist nano pricks**',
        f'Don\'t forget your HG snake pods\n**{name} - You\'re all elitist nano pricks**',
        f'So many 100mns, must be a Tuskers copy\n**{name} - You\'re all elitist nano pricks**'
    ])


def group_blobber_generator(name):
    return random.choice([
        f'FC when do I hit F1?\n**{name} - Don\'t forget your 5 Monitors**',
        f'FC can I bring my drake?\n**{name} - You\'re all blobbers**',
        f'Who is the anchor?\n**{name} - Blobbers, Blobbers, blobbers ... and a few more**',
        f'How\'s that blue donut treating you?\n**{name} - - You\'re all blobbers**',
        f'You must be some "feared" nullsec group.\n**{name} - You\'re all blobbers**',
        f'Theorycrafting is only for FC\'s right? \n**{name} - - You\'re all blobbers**',
        f'Sky marshall said stay docked.\n**{name} - - You\'re all blobbers**',
        f'At least you have a strong presence on reddit! \n**{name}- You\'re all blobbers**'
    ])


def group_midgang_generator(name):
    return random.choice([
        f'You should probably listen to <10 instead of TiS.\n**{name} - Almost...still not cool enough to be elitist**',
        f'Well you guys tried, but you should try harder.\n**{name} - Almost...still not cool enough to be elitist**',
        f'Enough dudes on grid so that they surely all are tackled? \n**{name} - Not quite enough to be **',
        f'Protean Concept would be proud with so many OP ships on a Grid\n**{name} - Go from C4 to C2 and you are worth something **',
        f'Probably an input broadcaster.\n**{name} - Almost...still not cool enough to be elitist**',
        f'So you, your five friends each with 3 alts. Got it.\n**{name} - Almost...still not cool enough to be elitist**'
    ])


def judgment_phrase_generator(name, id, kills, days, group):
    if not group:
        if sum(kills.values()) < days / 4:
            return f"{name} - you are a true discord warrior!"

        small_gang = kills['solo'] + kills['five'] + kills['ten']
        blob_gang = kills['forty'] + kills['fifty'] + kills['blob']
        mid_gang = kills['fifteen'] + kills['twenty'] + kills['thirty']

        if id == 2113113522:
            return "<@242164531151765505> someone is looking for you"

        if max(kills, key=lambda key: kills[key]) == 'solo':
            return character_solo_generator(name) + character_activity_generator(name, kills,
                                                                                 days / 2)  # One Kill every other day
        elif small_gang < blob_gang and mid_gang < blob_gang:
            return character_blobber_generator(name) + character_activity_generator(name, kills,
                                                                                    2 * days)  # Two Kills a day
        elif mid_gang > small_gang:
            return character_midgang_generator(name) + character_activity_generator(name, kills,
                                                                                    2 * days)  # Two Kills a day
        else:
            return character_smallgang_generator(name) + character_activity_generator(name, kills,
                                                                                      days)  # One Kill a day
    else:
        if sum(kills.values()) < days / 2:
            return f"{name} - you guys are true discord warriors!"

        small_gang = kills['solo'] + kills['five'] + kills['ten']
        blob_gang = kills['forty'] + kills['fifty'] + kills['blob']
        mid_gang = kills['fifteen'] + kills['twenty'] + kills['thirty']

        if kills['solo'] > max(small_gang, mid_gang, blob_gang):
            return group_solo_generator(name)
        elif small_gang < blob_gang and mid_gang < blob_gang:
            return group_blobber_generator(name)
        elif mid_gang > small_gang:
            return group_midgang_generator(name)
        else:
            return group_smallgang_generator(name)


# Function to get all kills from a zkb link
async def gather_buckets(zkill_url, end_date, aggregate):
    buckets = {
        "solo": 0,
        "five": 0,
        "ten": 0,
        "fifteen": 0,
        "twenty": 0,
        "thirty": 0,
        "forty": 0,
        "fifty": 0,
        "blob": 0,
    }

    async for kill in fetch_kill_until(zkill_url, start=end_date):
        pilots = len(kill["attackers"])
        friendlies = max(1, len([a for a in kill["attackers"] if
                                 "corporation_id" in a and a["corporation_id"] == aggregate or "alliance_id" in a and a[
                                     "alliance_id"] == aggregate]))
        if pilots == 1:
            buckets["solo"] += friendlies
        elif pilots < 5:
            buckets["five"] += friendlies
        elif pilots < 10:
            buckets["ten"] += friendlies
        elif pilots < 15:
            buckets["fifteen"] += friendlies
        elif pilots < 20:
            buckets["twenty"] += friendlies
        elif pilots < 30:
            buckets["thirty"] += friendlies
        elif pilots < 40:
            buckets["forty"] += friendlies
        elif pilots < 50:
            buckets["fifty"] += friendlies
        elif pilots >= 50:
            buckets["blob"] += friendlies

    return buckets

PLOT_COLOR = 'darkgray'

# Default amount of days to look at per entity kind
DEFAULT_DAYS = {
    "character": 180,
    "corporation": 30,
    "alliance": 14,
}


def make_plot(kill_buckets, title):
    """Renders the bucket bar chart into a png file in memory."""
    figure = Figure()
    axes = figure.subplots()
    axes.bar(kill_buckets.keys(), kill_buckets.values(), align='center', alpha=0.5, color=PLOT_COLOR)
    axes.set_ylabel('Number of Kills', color=PLOT_COLOR, weight='bold')
    axes.set_title(title, color=PLOT_COLOR, weight='bold')
    axes.tick_params(colors=PLOT_COLOR)
    for spine in axes.spines.values():
        spine.set_edgecolor(PLOT_COLOR)

    buffer = BytesIO()
    figure.savefig(buffer, format='png', transparent=True)
    buffer.seek(0)
    return buffer


class KillbucketCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="killbucket",
        description="Shows how many pilots are usually involved on the kills of a character, corp or alliance."
    )
    @app_commands.describe(
        name="Name or ID of the character, corporation or alliance",
        kind="Only needed if the name is ambiguous (default: character, then corporation, then alliance)",
        days="How many days to look back (default: character 180, corporation 30, alliance 14)",
        alltime="Look at all kills ever, instead of the last few days (slow!)",
    )
    @slash_command_error_handler
    async def killbucket(
            self,
            interaction: Interaction,
            name: str,
            kind: Optional[Literal["character", "corporation", "alliance"]] = None,
            days: Optional[app_commands.Range[int, 1, 3650]] = None,
            alltime: bool = False,
    ):
        """
        **Calculates buckets based on recent amount of Pilots involved in Killmails:**
        - For Characters         180 Days
        - For Corporations        30 Days
        - For Alliances           14 Days
        **And then assigns them into groups:**
        - For Small Gang     1 -   9 pilots
        - For Mid Gang     10 - 29 pilots
        - For Blob              30 +      pilots
        """
        try:
            entity_id, kind, name, url = await resolve_zkill_entity(name, kind)
        except ValueError:
            await interaction.followup.send(f"I'm not sure who or what {name} is.")
            return

        group = kind != "character"

        days = days or DEFAULT_DAYS[kind]
        until = datetime.now(UTC) - timedelta(days=days)

        if alltime:
            until = datetime(2003, 5, 6, tzinfo=UTC)  # Eve release date
            days = (datetime.now(UTC) - until).days

        await interaction.followup.send(start_phrase_generator(group) + '\n This might take a minute...')

        kill_buckets = await gather_buckets(
            f"{url}kills/",
            until,
            aggregate=entity_id if group else None
        )

        plot = make_plot(
            kill_buckets,
            f"Involved Pilots per KM for {name} in the past {days} days{' (per individual pilot)' if group else ''}"
        )

        await interaction.followup.send(
            content=judgment_phrase_generator(name, entity_id, kill_buckets, days, group),
            file=discord.File(plot, filename="killbucket.png"),
        )

    @app_commands.command(
        name="linkkb",
        description="Links the zKillboard page of a character."
    )
    @app_commands.describe(name="Name or ID of the character")
    @slash_command_error_handler
    async def linkkb(self, interaction: Interaction, name: str):
        try:
            entity_id, _, _, _ = await resolve_zkill_entity(name, "character")
        except ValueError:
            await interaction.followup.send('I\'m not sure who that is')
            return

        await interaction.followup.send(f"https://zkillboard.com/character/{entity_id}/")


async def setup(bot):
    await bot.add_cog(KillbucketCog(bot))
