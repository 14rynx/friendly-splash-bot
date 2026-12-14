# Welcome to the friendly-splash-bot repository!

## History

Over the last two years, I have come up with quite a lot of small scripts for Eve-Online over the course of theorycrafting on [friendly-splash.space](https://friendly-splash.space/). Originally, these would live in some collab notebook that people would have to run, which was always a hassle for non-coding people. At the same time I had also picked up after propeine's awesome Killbucket bot broke due to some API changes. So eventually I decided to slowly move all of these scripts over to this discord bot, and make commands, so that the days of using colab scripts are over. If you just want to use some function, you can use the bot at the [Friendly-Splash Discord](https://discord.gg/pbhqQSVmV4) or maybe also the <10 Discord.

## Running

This repository serves as a way that you can look at the individual algorithms and things that I have implemented for your own use.
If you happen to want to mess around with stuff, I still have quite a lot of the original collab scripts uppon request.

## Inviting the bot to your Discord

You can use the following [invite link](https://discord.com/api/oauth2/authorize?client_id=903314259092590643&permissions=52224&scope=bot)

Please note that some of these commands are somewhat computationally (or network) expensive. Currently my server is handling this just fine, but I might have to limit restrict where the bot runs in the future.

## Installing the bot on your own server

1. Git pull the repo
2. Install the requirements.txt
3. Head over to the [Discord Developer Page](https://discord.com/developers/applications) and create an application, then copy the Token from the Bot page
4. Provide the token as the `DISCORD_TOKEN` environment variable, either by copying `.env.example` to `.env` and running `docker compose up -d --build`, or by running `python main.py` from `src/` with the variable set
5. Invite the bot to your discord server with 52224 as permission in the invite link. 
 It should look something like this: `https://discord.com/api/oauth2/authorize?client_id=___something____&permissions=52224&scope=bot%20applications.commands`

### Customization

Commands live in `src/commands/` as discord.py extensions and are enabled in the `extensions` list in `src/main.py`.
To add a new one, write a Cog with slash commands like the existing ones:
```python
class SomethingCog(commands.Cog):
    @app_commands.command(name="something", description="Does something.")
    @slash_command_error_handler  # defers the interaction, so answer with interaction.followup.send
    async def something(self, interaction: Interaction, argument: str):
        ...


async def setup(bot):
    await bot.add_cog(SomethingCog(bot))
```

## Commands available

All commands are slash commands, Discord shows their arguments and descriptions while typing.

Enabled by default:
- /multi (search for combinations of any abyssal modules with combined requirements, e.g. `modules: msb msb` `filters: --cpu max 200 --hp/s sort desc`)
- /gyros, /magstabs, /entropics, /ballistics, /heatsinks (gives you a pareto optimal set of damage mods with the abyssals currently on contract)
- /amulets, /ascendancies, /asklepians, /crystals, /halos, /harvests, /hydras, /mimesis, /nirvanas, /nomads, /raptures, /saviors, /snakes, /talismans, /virtues (gives you pareto-optimal implant sets for a price range, including hardwirings)
- /killbucket (originally from the Killbucket Discord Bot, with some extra stuff)
- /linkkb (originally from the Killbucket Discord Bot)
- /blobfactor (the infamous one)
- /corp (Gives you a quick summary of timezone and size of a corp)

Available, but disabled in `src/main.py`:
- /heat and /heatshow (gives you the best heating layout for some amount of highslots, and shows the heat of a layout)
- /roll (given a set of ships, tells you how to roll your wh)
