"""`outreach run` — single prospect outreach generation."""

import asyncio

import typer
from rich.prompt import Prompt

from ...models.prospect import Prospect
from ..display import (
    print_stage,
    print_research_summary,
    print_message_draft,
    console,
)

app = typer.Typer()


@app.command()
def run(
    company: str = typer.Argument(help="Company name"),
    url: str = typer.Option(None, "--url", "-u", help="Company website URL"),
    contact: str = typer.Option(None, "--contact", "-c", help="Contact person name"),
    role: str = typer.Option(None, "--role", "-r", help="Contact role (founder/cto/eng_lead)"),
    linkedin: str = typer.Option(None, "--linkedin", "-l", help="Contact LinkedIn URL"),
    notes: str = typer.Option(None, "--notes", "-n", help="Extra notes"),
    skip_review: bool = typer.Option(False, "--yes", "-y", help="Skip human review"),
):
    """Research a company and generate personalized outreach messages."""
    asyncio.run(_run_async(company, url, contact, role, linkedin, notes, skip_review))


async def _run_async(company, url, contact, role, linkedin, notes, skip_review):
    from ...utils.config import load_config
    from ...graph.workflow import OutreachWorkflow

    config = load_config()
    workflow = OutreachWorkflow(config)

    prospect = Prospect(
        company_name=company,
        company_url=url,
        contact_name=contact,
        contact_role=role,
        contact_linkedin=linkedin,
        notes=notes,
    )

    console.print(f"\n  [bold cyan]Starting outreach for {company}...[/bold cyan]\n")

    # Stage callback for progress display
    def on_stage(stage, state):
        print_stage(stage, company)

    # Run the pipeline
    state = await workflow.run(prospect, on_stage_change=on_stage)

    if state.current_stage == "failed":
        console.print(f"\n  [bold red]Failed:[/bold red] {'; '.join(state.errors)}")
        raise typer.Exit(1)

    # Show research summary
    if state.research:
        print_research_summary(state.research)

    # Show generated messages
    if state.draft:
        console.print()
        print_message_draft(state.draft, state.verification)

    # Human review
    if not skip_review and state.draft:
        console.print()
        action = Prompt.ask(
            "  [bold]Action[/bold]",
            choices=["approve", "edit", "reject", "quit"],
            default="approve",
        )

        if action == "approve":
            state.human_approved = True
            _save_to_db(prospect, state.draft, state.verification)
            console.print("  [green]Saved and approved![/green]")
        elif action == "edit":
            console.print("  [dim]Edit mode — paste your edited DM (empty line to finish):[/dim]")
            edited_dm = _read_multiline()
            console.print("  [dim]Paste your edited email body (empty line to finish):[/dim]")
            edited_email = _read_multiline()
            state.human_edits = {
                "linkedin_dm": edited_dm if edited_dm else None,
                "cold_email_body": edited_email if edited_email else None,
            }
            state.human_approved = True
            _save_to_db(prospect, state.draft, state.verification, state.human_edits)
            console.print("  [green]Saved with edits![/green]")
        elif action == "reject":
            console.print("  [yellow]Discarded.[/yellow]")
        else:
            console.print("  [dim]Quit.[/dim]")
    elif state.draft:
        _save_to_db(prospect, state.draft, state.verification)
        console.print("  [green]Saved![/green]")

    # Print usage summary
    console.print(
        f"\n  [dim]Tokens: {state.total_tokens_used} | Cost: ${state.estimated_cost_usd:.4f}[/dim]\n"
    )


def _save_to_db(prospect, draft, verification, edits=None):
    """Save prospect and message to database."""
    try:
        from ...db.database import Database
        from ...db.repositories import ProspectRepository, MessageRepository

        db = Database()
        db.initialize()

        prospect_repo = ProspectRepository(db)
        message_repo = MessageRepository(db)

        # Create or get prospect
        existing = prospect_repo.get_by_company(prospect.company_name)
        if existing:
            prospect_id = existing["id"]
        else:
            prospect_id = prospect_repo.create(
                company_name=prospect.company_name,
                company_url=prospect.company_url,
                linkedin_url=prospect.linkedin_url,
                contact_name=prospect.contact_name,
                contact_role=prospect.contact_role,
                contact_linkedin=prospect.contact_linkedin,
            )

        # Apply edits if any
        dm_text = draft.linkedin_dm
        email_text = draft.cold_email_body
        if edits:
            if edits.get("linkedin_dm"):
                dm_text = edits["linkedin_dm"]
            if edits.get("cold_email_body"):
                email_text = edits["cold_email_body"]

        # Save message
        dm_score = verification.get("dm_score", 0) if verification else 0
        email_score = verification.get("email_score", 0) if verification else 0

        message_repo.create(
            prospect_id=prospect_id,
            linkedin_dm=dm_text,
            cold_email_subject=draft.cold_email_subject,
            cold_email_body=email_text,
            project_used=draft.project_used,
            hook_used=draft.hook_used,
            signal_referenced=draft.signal_referenced,
            dm_word_count=len(dm_text.split()),
            email_word_count=len(email_text.split()),
            dm_score=dm_score,
            email_score=email_score,
            status="approved",
        )

        db.close()
    except Exception as e:
        console.print(f"  [yellow]Warning: Could not save to DB: {e}[/yellow]")


def _read_multiline() -> str:
    """Read multiline input from user."""
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines)
