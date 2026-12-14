from typing import Optional

from discord import Interaction, app_commands
from discord.ext import commands

from utils import slash_command_error_handler

# Default heat attenuation per amount of rack slots
FACTORS = {
    8: 0.82,
    7: 0.79,
    6: 0.76,
    5: 0.71,
    4: 0.63,
    3: 0.50,
    2: 0.25,
    1: 1
}


class HeatComparison:
    """Builds the heat message and remembers the last run, to show the change to it."""

    def __init__(self):
        self.last = False
        self.average = 0
        self.max = 0

    def __call__(self, guns, factor=None, stat_all=False):
        output = calc_heat(guns, factor=factor)

        if not stat_all:
            active_only = [a * b for a, b in zip(output, guns)]
            new_average = sum(active_only) / sum(guns)
            new_max = max(active_only)
        else:
            new_average = sum(output) / len(output)
            new_max = max(output)

        if self.last:
            change_avg = f"({abs(new_average - self.average):.3f} " + (
                "lower than last run)" if new_average < self.average else "higher than last run)")
            change_max = f"({abs(new_max - self.max):.3f} " + (
                "lower than last run)" if new_max < self.max else "higher than last run)")
        else:
            change_avg, change_max = "", ""
            self.last = True

        self.average = new_average
        self.max = new_max

        ret = [
            '**Heat for Arrangement:**',
            " ".join([f"{s}        " for s in guns]),
            " ".join([f"{s:.3f}" for s in output]),
            "",
            f"Average:      {self.average:.3f}    {change_avg}",
            f"Maximum:  {self.max:.3f}    {change_max}"
        ]

        return "\n".join(ret)


def calc_heat(guns, factor=None):
    if not factor:
        factor = FACTORS[len(guns)]

    output = [0] * len(guns)

    for x_dist, val in enumerate(guns):
        for y_dist in range(len(output)):
            output[y_dist] += val * factor ** (abs(x_dist - y_dist))

    return output


def best_layout(total, guns):
    if guns == 1:
        return "x" + "-" * (total - 1)

    empty = total - guns
    return "x" * (guns // 2) + "-" * (empty // 2) + "x" * (guns % 2) + "-" * (empty - empty // 2) + "x" * (guns // 2)


class HeatCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.comparisons = {}  # user id -> HeatComparison

    @app_commands.command(
        name="heat",
        description="Gives the best heating layout for an amount of guns in a rack."
    )
    @app_commands.describe(
        total_slots="Total amount of slots in the rack",
        guns="Amount of overheated modules (guns) to place",
    )
    @slash_command_error_handler
    async def heat(
            self,
            interaction: Interaction,
            total_slots: app_commands.Range[int, 1, 8],
            guns: app_commands.Range[int, 1, 8],
    ):
        if guns > total_slots:
            await interaction.followup.send("More guns than slots doesn't work")
            return

        await interaction.followup.send(best_layout(total_slots, guns))

    @app_commands.command(
        name="heatshow",
        description="Shows how much heat each slot of a rack layout receives."
    )
    @app_commands.describe(
        layout="Rack layout with X for heated modules and - for others, e.g. XX--XX",
        factor="Heat attenuation factor (optional, defaults to the value for the rack size)",
        all_slots="Calculate the statistics over all slots instead of only the heated ones",
    )
    @slash_command_error_handler
    async def heatshow(
            self,
            interaction: Interaction,
            layout: str,
            factor: Optional[app_commands.Range[float, 0.0, 1.0]] = None,
            all_slots: bool = False,
    ):
        guns = [1 if x in "Xx" else 0 for x in layout.strip()]

        if not 1 <= len(guns) <= 8 or sum(guns) == 0:
            await interaction.followup.send(
                "The layout needs between 1 and 8 slots with at least one X, e.g. `XX--XX`."
            )
            return

        comparison = self.comparisons.setdefault(interaction.user.id, HeatComparison())
        await interaction.followup.send(comparison(guns, factor=factor, stat_all=all_slots))


async def setup(bot):
    await bot.add_cog(HeatCog(bot))
