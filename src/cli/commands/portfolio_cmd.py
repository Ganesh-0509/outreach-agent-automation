"""`outreach portfolio` — manage portfolio projects."""

import typer

from ..display import print_portfolio, console

app = typer.Typer()


@app.command("portfolio")
def portfolio_cmd(
    action: str = typer.Argument("list", help="Action: scan, list"),
    dir_path: str = typer.Option(None, "--dir", "-d", help="Intelligence directory path"),
):
    """Manage portfolio projects used in outreach."""
    from ...db.database import Database
    from ...db.repositories import PortfolioRepository

    db = Database()
    db.initialize()
    repo = PortfolioRepository(db)

    if action == "scan":
        from ...utils.config import load_config
        from ...utils.portfolio import PortfolioLoader

        config = load_config()
        intelligence_dir = dir_path or config.portfolio.intelligence_dir
        loader = PortfolioLoader(intelligence_dir, repo)
        loaded = loader.scan_and_load()
        console.print(f"\n  [green]Loaded {len(loaded)} projects from {intelligence_dir}[/green]\n")
    elif action == "list":
        projects = repo.list_all()
        if not projects:
            console.print("  [dim]No projects loaded. Run: outreach portfolio scan[/dim]")
        else:
            print_portfolio(projects)

    db.close()
