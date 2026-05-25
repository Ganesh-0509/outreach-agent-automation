"""Rich display helpers — tables, panels, progress bars."""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

console = Console()


def print_banner():
    """Print the app banner."""
    console.print(Panel(
        "[bold cyan]* Outreach Intelligence Agent[/bold cyan]\n"
        "[dim]Hyper-personalized cold emails & LinkedIn DMs[/dim]",
        border_style="cyan",
    ))


def print_stage(stage: str, company: str):
    """Print current pipeline stage."""
    stage_map = {
        "research": ("[>]", "Researching"),
        "mapping": ("[*]", "Mapping project"),
        "writing": ("[w]", "Writing messages"),
        "verifying": ("[v]", "Verifying quality"),
        "pending_review": ("[?]", "Ready for review"),
        "failed": ("[x]", "Failed"),
    }
    emoji, label = stage_map.get(stage, ("[...]", stage))
    console.print(f"  {emoji}  {label} [bold]{company}[/bold]...")


def print_research_summary(research):
    """Print a summary of research results."""
    table = Table(title="Research Results", show_header=False, border_style="dim")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Company", research.name)
    table.add_row("Location", research.location or "Unknown")
    if research.funding_stage:
        table.add_row("Funding", f"{research.funding_stage} {research.funding_amount or ''}")
    if research.tech_stack:
        table.add_row("Stack", ", ".join(research.tech_stack[:5]))
    table.add_row("Problem", (research.core_problem or "Unknown")[:100])
    contact = research.best_contact
    if contact:
        table.add_row("Contact", f"{contact['name']} ({contact['role']})")
    table.add_row("Signals", f"{len(research.recent_signals)} recent signals found")
    table.add_row("Quality", research.research_quality)

    console.print(table)


def print_message_draft(draft, verification=None):
    """Print generated messages for review."""
    # LinkedIn DM
    dm_panel = Panel(
        draft.linkedin_dm,
        title="[bold cyan]LinkedIn DM[/bold cyan]",
        subtitle=f"{draft.dm_word_count}/120 words",
        border_style="cyan",
    )
    console.print(dm_panel)

    # Cold Email
    email_text = f"[bold]Subject:[/bold] {draft.cold_email_subject}\n\n{draft.cold_email_body}"
    email_panel = Panel(
        email_text,
        title="[bold green]Cold Email[/bold green]",
        subtitle=f"{draft.email_word_count}/200 words",
        border_style="green",
    )
    console.print(email_panel)

    # Metadata
    meta = Table(show_header=False, border_style="dim")
    meta.add_column("Key", style="bold")
    meta.add_column("Value")
    meta.add_row("Project used", draft.project_used)
    meta.add_row("Hook", draft.hook_used[:80])
    meta.add_row("Signal", draft.signal_referenced[:80])
    console.print(meta)

    # Verification
    if verification:
        score_color = "green" if verification.get("passed") else "red"
        console.print(
            f"\n  Quality: [{score_color}]DM {verification.get('dm_score', 0):.0f}/100 | "
            f"Email {verification.get('email_score', 0):.0f}/100[/{score_color}]"
        )
        if verification.get("suggestions"):
            console.print("  [dim]Suggestions:[/dim]")
            for s in verification["suggestions"][:3]:
                console.print(f"    [dim]- {s}[/dim]")


def print_history(messages: list[dict]):
    """Print message history table."""
    table = Table(title="Outreach History", border_style="cyan")
    table.add_column("ID", style="dim")
    table.add_column("Company", style="bold")
    table.add_column("Contact")
    table.add_column("Project")
    table.add_column("DM Score")
    table.add_column("Email Score")
    table.add_column("Status")
    table.add_column("Date", style="dim")

    for msg in messages:
        status_style = "green" if msg.get("status") == "sent" else "yellow"
        table.add_row(
            str(msg.get("id", "")),
            msg.get("company_name", ""),
            msg.get("contact_name", ""),
            msg.get("project_used", ""),
            f"{msg.get('dm_score', 0):.0f}",
            f"{msg.get('email_score', 0):.0f}",
            f"[{status_style}]{msg.get('status', 'draft')}[/{status_style}]",
            str(msg.get("created_at", ""))[:10],
        )

    console.print(table)


def print_portfolio(projects: list[dict]):
    """Print portfolio projects table."""
    table = Table(title="Portfolio Projects", border_style="cyan")
    table.add_column("Key", style="bold")
    table.add_column("Name")
    table.add_column("Description", max_width=50)
    table.add_column("Lead with when", max_width=40)

    for p in projects:
        table.add_row(
            p.get("project_key", ""),
            p.get("project_name", ""),
            (p.get("description", "") or "")[:50],
            (p.get("lead_with_when", "") or "")[:40],
        )

    console.print(table)


def create_progress() -> Progress:
    """Create a Rich progress bar."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    )


class Group:
    """Group multiple renderables."""

    def __init__(self, *renderables):
        self.renderables = renderables

    def __rich_console__(self, console, options):
        for r in self.renderables:
            yield r
