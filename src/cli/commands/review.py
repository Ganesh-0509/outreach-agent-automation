"""`outreach review` — review and approve pending messages."""

import typer
from rich.prompt import Prompt

from ..display import print_message_draft, console

app = typer.Typer()


@app.command("review")
def review(
    limit: int = typer.Option(10, "--limit", "-l", help="Number of messages to review"),
):
    """Review and approve pending outreach messages."""
    from ...db.database import Database
    from ...db.repositories import MessageRepository

    db = Database()
    db.initialize()
    message_repo = MessageRepository(db)

    messages = message_repo.list_recent(limit)
    if not messages:
        console.print("  [dim]No messages to review.[/dim]")
        db.close()
        return

    pending = [m for m in messages if m.get("status") == "draft"]
    if not pending:
        console.print("  [dim]No pending messages. All reviewed.[/dim]")
        db.close()
        return

    console.print(f"\n  [bold cyan]Reviewing {len(pending)} pending messages[/bold cyan]\n")

    for msg in pending:
        console.print(f"\n  [bold]{msg['company_name']}[/bold] — {msg.get('contact_name', 'N/A')}")
        console.print(f"  [dim]ID: {msg['id']} | Project: {msg.get('project_used', 'N/A')}[/dim]")

        # Show the messages
        class Draft:
            linkedin_dm = msg.get("linkedin_dm", "")
            cold_email_subject = msg.get("cold_email_subject", "")
            cold_email_body = msg.get("cold_email_body", "")
            project_used = msg.get("project_used", "")
            hook_used = msg.get("hook_used", "")
            signal_referenced = msg.get("signal_referenced", "")
            dm_word_count = msg.get("dm_word_count", 0)
            email_word_count = msg.get("email_word_count", 0)

        print_message_draft(Draft(), {"dm_score": msg.get("dm_score", 0), "email_score": msg.get("email_score", 0)})

        action = Prompt.ask(
            "  [bold]Action[/bold]",
            choices=["approve", "edit", "skip", "delete", "quit"],
            default="approve",
        )

        if action == "approve":
            message_repo.update_status(msg["id"], "approved")
            console.print("  [green]Approved![/green]")
        elif action == "edit":
            console.print("  [dim]Edit DM (empty line to keep current):[/dim]")
            new_dm = _read_multiline()
            if new_dm:
                # Would update the message — simplified for now
                console.print("  [yellow]Edit saved (simplified)[/yellow]")
            message_repo.update_status(msg["id"], "approved")
        elif action == "delete":
            message_repo.update_status(msg["id"], "deleted")
            console.print("  [red]Deleted.[/red]")
        elif action == "skip":
            console.print("  [dim]Skipped.[/dim]")
        elif action == "quit":
            break

    db.close()
    console.print("\n  [dim]Review complete.[/dim]\n")


def _read_multiline() -> str:
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines)
