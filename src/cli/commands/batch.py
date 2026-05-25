"""`outreach batch` — batch process prospects from CSV."""

import asyncio
from pathlib import Path

import typer
from rich.progress import Progress, SpinnerColumn, TextColumn

from ...models.prospect import Prospect
from ..display import print_message_draft, console

app = typer.Typer()


@app.command("batch")
def batch(
    csv_file: Path = typer.Argument(help="CSV file with prospects"),
    skip_review: bool = typer.Option(False, "--yes", "-y", help="Skip human review for all"),
    campaign_name: str = typer.Option(None, "--name", "-n", help="Campaign name"),
):
    """Process multiple prospects from a CSV file.

    CSV columns: company_name, company_url, contact_name, contact_role, contact_linkedin, notes
    """
    if not csv_file.exists():
        console.print(f"  [red]File not found: {csv_file}[/red]")
        raise typer.Exit(1)

    import pandas as pd
    df = pd.read_csv(csv_file)
    if "company_name" not in df.columns:
        console.print("  [red]CSV must have 'company_name' column[/red]")
        raise typer.Exit(1)

    prospects = []
    for _, row in df.iterrows():
        prospects.append(Prospect(
            company_name=row["company_name"],
            company_url=row.get("company_url"),
            contact_name=row.get("contact_name"),
            contact_role=row.get("contact_role"),
            contact_linkedin=row.get("contact_linkedin"),
            notes=row.get("notes"),
        ))

    name = campaign_name or f"batch-{csv_file.stem}"
    asyncio.run(_batch_async(prospects, name, skip_review))


async def _batch_async(prospects: list[Prospect], campaign_name: str, skip_review: bool):
    from ...utils.config import load_config
    from ...graph.workflow import OutreachWorkflow
    from ...db.database import Database
    from ...db.repositories import ProspectRepository, MessageRepository, CampaignRepository

    config = load_config()
    workflow = OutreachWorkflow(config)

    console.print(f"\n  [bold cyan]Starting batch: {campaign_name} ({len(prospects)} prospects)[/bold cyan]\n")

    # Create campaign in DB
    db = Database()
    db.initialize()
    campaign_repo = CampaignRepository(db)
    campaign_id = campaign_repo.create(campaign_name, len(prospects))

    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing...", total=len(prospects))

        for i, prospect in enumerate(prospects):
            progress.update(task, description=f"Researching {prospect.company_name}...")

            state = await workflow.run(prospect)
            results.append(state)

            if state.draft and (skip_review or state.current_stage != "failed"):
                _save_to_db(db, prospect, state.draft, state.verification, campaign_id)

            progress.advance(task)

    # Summary
    completed = sum(1 for r in results if r.current_stage != "failed")
    failed = len(results) - completed
    campaign_repo.update_progress(campaign_id, completed, failed)
    if failed == 0:
        campaign_repo.complete(campaign_id)

    console.print(f"\n  [bold green]Batch complete:[/bold green] {completed} succeeded, {failed} failed")

    # Print all results
    for state in results:
        if state.draft:
            console.print(f"\n  --- {state.prospect.company_name} ---")
            print_message_draft(state.draft, state.verification)

    db.close()


def _save_to_db(db, prospect, draft, verification, campaign_id):
    """Save batch result to database."""
    try:
        prospect_repo = ProspectRepository(db)
        message_repo = MessageRepository(db)

        existing = prospect_repo.get_by_company(prospect.company_name)
        prospect_id = existing["id"] if existing else prospect_repo.create(
            company_name=prospect.company_name,
            company_url=prospect.company_url,
            contact_name=prospect.contact_name,
            contact_role=prospect.contact_role,
        )

        dm_score = verification.get("dm_score", 0) if verification else 0
        email_score = verification.get("email_score", 0) if verification else 0

        message_repo.create(
            prospect_id=prospect_id,
            linkedin_dm=draft.linkedin_dm,
            cold_email_subject=draft.cold_email_subject,
            cold_email_body=draft.cold_email_body,
            project_used=draft.project_used,
            hook_used=draft.hook_used,
            signal_referenced=draft.signal_referenced,
            dm_word_count=draft.dm_word_count,
            email_word_count=draft.email_word_count,
            dm_score=dm_score,
            email_score=email_score,
            status="draft",
        )
    except Exception as e:
        console.print(f"  [yellow]Warning: DB save failed for {prospect.company_name}: {e}[/yellow]")
