"""Main entry point — Typer CLI app that registers all commands."""

import typer

from .cli.commands.run import run
from .cli.commands.batch import batch
from .cli.commands.review import review
from .cli.commands.history import history
from .cli.commands.config_cmd import config_cmd
from .cli.commands.portfolio_cmd import portfolio_cmd
from .cli.display import print_banner, console

app = typer.Typer(
    name="outreach",
    help="* Outreach Intelligence Agent — hyper-personalized cold emails & LinkedIn DMs",
    no_args_is_help=True,
)

# Register commands
app.command(name="run")(run)
app.command(name="batch")(batch)
app.command(name="review")(review)
app.command(name="history")(history)
app.command(name="config")(config_cmd)
app.command(name="portfolio")(portfolio_cmd)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """* Outreach Intelligence Agent — multi-agent system for personalized outreach."""
    if ctx.invoked_subcommand is None:
        print_banner()
        console.print()
        console.print("  [bold]Commands:[/bold]")
        console.print("    outreach run COMPANY       Research and generate outreach")
        console.print("    outreach batch FILE.csv    Process multiple prospects")
        console.print("    outreach review            Review pending messages")
        console.print("    outreach history           View past outreach")
        console.print("    outreach portfolio scan    Load project intelligence files")
        console.print("    outreach config show       Show configuration")
        console.print()


if __name__ == "__main__":
    app()
