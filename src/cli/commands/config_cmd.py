"""`outreach config` — manage configuration."""

import typer
import yaml
from rich.table import Table

from ...utils.config import load_config, CONFIG_PATH
from ..display import console

app = typer.Typer()


@app.command("config")
def config_cmd(
    action: str = typer.Argument("show", help="Action: show, set"),
    key: str = typer.Option(None, "--key", "-k", help="Config key to set"),
    value: str = typer.Option(None, "--value", "-v", help="Value to set"),
):
    """Show or modify configuration."""
    if action == "show":
        _show_config()
    elif action == "set" and key and value:
        _set_config(key, value)
    else:
        console.print("  [dim]Usage: outreach config show | outreach config set --key X --value Y[/dim]")


def _show_config():
    config = load_config()

    table = Table(title="Configuration", border_style="cyan")
    table.add_column("Key", style="bold")
    table.add_column("Value")

    table.add_row("LLM Primary Model", config.llm.primary_model)
    table.add_row("LLM Fallback Model", config.llm.fallback_model)
    table.add_row("Max Retries", str(config.outreach.max_retries))
    table.add_row("DM Max Words", str(config.outreach.linkedin_dm_max_words))
    table.add_row("Email Max Words", str(config.outreach.cold_email_max_words))
    table.add_row("Quality Threshold", str(config.outreach.quality_threshold))
    table.add_row("User Name", config.user.name)
    table.add_row("GitHub", config.user.github)
    table.add_row("Location", config.user.location)
    table.add_row("Looking For", config.user.looking_for)
    table.add_row("Intelligence Dir", config.portfolio.intelligence_dir)

    console.print(table)


def _set_config(key: str, value: str):
    """Set a config value in config.yaml."""
    if not CONFIG_PATH.exists():
        console.print(f"  [yellow]Config file not found: {CONFIG_PATH}[/yellow]")
        return

    with open(CONFIG_PATH, "r") as f:
        data = yaml.safe_load(f) or {}

    # Navigate nested keys (e.g., "llm.primary_model")
    parts = key.split(".")
    current = data
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        current = current[part]

    # Try to parse value as appropriate type
    try:
        parsed = int(value)
    except ValueError:
        try:
            parsed = float(value)
        except ValueError:
            if value.lower() in ("true", "false"):
                parsed = value.lower() == "true"
            else:
                parsed = value

    current[parts[-1]] = parsed

    with open(CONFIG_PATH, "w") as f:
        yaml.dump(data, f, default_flow_style=False)

    console.print(f"  [green]Set {key} = {value}[/green]")
