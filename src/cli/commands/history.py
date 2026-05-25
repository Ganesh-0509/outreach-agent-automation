"""`outreach history` — view past outreach messages."""

import typer

from ..display import print_history, console

app = typer.Typer()


@app.command("history")
def history(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of messages to show"),
    campaigns: bool = typer.Option(False, "--campaigns", "-c", help="Show campaigns instead"),
):
    """View outreach history."""
    from ...db.database import Database
    from ...db.repositories import MessageRepository, CampaignRepository

    db = Database()
    db.initialize()

    if campaigns:
        _show_campaigns(db, limit)
    else:
        _show_messages(db, limit)

    db.close()


def _show_messages(db, limit):
    message_repo = MessageRepository(db)
    messages = message_repo.list_recent(limit)
    if not messages:
        console.print("  [dim]No outreach messages yet.[/dim]")
        return
    print_history(messages)


def _show_campaigns(db, limit):
    campaign_repo = CampaignRepository(db)
    campaigns = campaign_repo.list_recent(limit)
    if not campaigns:
        console.print("  [dim]No campaigns yet.[/dim]")
        return

    from rich.table import Table
    table = Table(title="Campaigns", border_style="cyan")
    table.add_column("ID", style="dim")
    table.add_column("Name", style="bold")
    table.add_column("Status")
    table.add_column("Progress")
    table.add_column("Created", style="dim")

    for c in campaigns:
        status_color = "green" if c["status"] == "completed" else "yellow"
        table.add_row(
            str(c["id"]),
            c["name"],
            f"[{status_color}]{c['status']}[/{status_color}]",
            f"{c['completed_prospects']}/{c['total_prospects']}",
            str(c.get("created_at", ""))[:10],
        )

    console.print(table)
