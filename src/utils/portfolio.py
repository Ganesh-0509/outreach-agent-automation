"""Portfolio loader — parses project intelligence .md files into structured data."""

import re
from pathlib import Path
from typing import Optional

import structlog

from ..db.repositories import PortfolioRepository

logger = structlog.get_logger()

# Mapping of filename patterns to project keys
PROJECT_KEY_MAP = {
    "campusync": "campusync",
    "campus-sync": "campusync",
    "credifi": "credifi",
    "mediassistai": "mediassistai",
    "mediassist": "mediassistai",
    "jana-naadi": "jananaadi",
    "jananaadi": "jananaadi",
    "sahaay": "sahaayai",
    "sahaay-ai": "sahaayai",
    "nexora": "nexora",
    "chakrafit": "chakrafit",
    "pharma": "pharma_insights",
    "smart-resource": "smart_resource",
    "dump-zone": "dump_zone",
    "block-busters": "block_busters",
    "block_busters": "block_busters",
    "ops-pilot": "opspilot",
    "opspilot": "opspilot",
    "isro": "isro_havk",
    "finmate": "finmate",
}


class PortfolioLoader:
    """Loads and parses project intelligence markdown files."""

    def __init__(self, intelligence_dir: str, repo: PortfolioRepository):
        self.intelligence_dir = Path(intelligence_dir)
        self.repo = repo

    def scan_and_load(self) -> list[dict]:
        """Scan directory for .md files and load into database."""
        if not self.intelligence_dir.exists():
            logger.warning("intelligence_dir_not_found", path=str(self.intelligence_dir))
            return []

        loaded = []
        for md_file in self.intelligence_dir.glob("*.md"):
            try:
                project = self._parse_file(md_file)
                if project:
                    self.repo.upsert(**project)
                    loaded.append(project)
                    logger.info("portfolio_loaded", project=project["project_key"])
            except Exception as e:
                logger.error("portfolio_load_failed", file=str(md_file), error=str(e))

        logger.info("portfolio_scan_complete", count=len(loaded))
        return loaded

    def _parse_file(self, filepath: Path) -> Optional[dict]:
        """Parse a single .md intelligence file into structured data."""
        content = filepath.read_text(encoding="utf-8")
        filename = filepath.stem.lower()

        # Determine project key
        project_key = self._detect_project_key(filename)
        if not project_key:
            logger.warning("unknown_project", file=filename)
            return None

        # Extract fields from markdown
        project_name = self._extract_field(content, "Project name") or filename
        description = self._extract_field(content, "One-line description") or ""
        stack = self._extract_stack(content)
        domain = self._extract_field(content, "Domain") or ""

        # Determine when to lead with this project
        lead_with_when = self._infer_lead_with(domain, stack, description)

        return {
            "project_key": project_key,
            "project_name": project_name,
            "description": description,
            "stack": stack,
            "lead_with_when": lead_with_when,
            "file_path": str(filepath),
            "raw_content": content[:5000],  # Store first 5000 chars
        }

    def _detect_project_key(self, filename: str) -> Optional[str]:
        """Map filename to project key."""
        for pattern, key in PROJECT_KEY_MAP.items():
            if pattern in filename:
                return key
        return filename.replace("-", "_").replace(" ", "_")

    def _extract_field(self, content: str, field_name: str) -> Optional[str]:
        """Extract a field value from markdown (looks for **Field:** or - **Field:** patterns)."""
        patterns = [
            rf"\*\*{re.escape(field_name)}:\*\*\s*(.+)",
            rf"-\s*\*\*{re.escape(field_name)}:\*\*\s*(.+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip().strip("*").strip()
        return None

    def _extract_stack(self, content: str) -> str:
        """Extract tech stack from the COMPLETE TECHNICAL STACK section."""
        stack_items = []
        # Look for framework/language mentions
        in_stack = False
        for line in content.split("\n"):
            if "TECHNICAL STACK" in line.upper():
                in_stack = True
                continue
            if in_stack and line.startswith("##"):
                break
            if in_stack and line.strip().startswith("- **"):
                item = line.strip().lstrip("- ").strip("*").split(":")[0].strip()
                if item and item not in ("Framework", "Language", "Key libraries"):
                    stack_items.append(item)

        return ", ".join(stack_items[:10]) if stack_items else ""

    def _infer_lead_with(self, domain: str, stack: str, description: str) -> str:
        """Infer when to lead with this project based on domain/stack."""
        combined = f"{domain} {stack} {description}".lower()

        signals = {
            "FinTech, credit, lending, payments": ["fintech", "credit", "lending", "payment", "banking"],
            "Healthcare AI, clinical, medical": ["health", "medical", "clinical", "pharma"],
            "EdTech, career, education": ["edtech", "career", "education", "campus", "student"],
            "AI, ML, automation, agents": ["ai", "ml", "machine learning", "agent", "automation", "llm"],
            "Data, analytics, visualization": ["data", "analytics", "visualization", "dashboard"],
            "Web3, blockchain, ZK": ["blockchain", "web3", "zk", "zero-knowledge", "ethereum"],
            "Full-stack, product, developer tools": ["full-stack", "fullstack", "developer", "productivity"],
        }

        matched = []
        for category, keywords in signals.items():
            if any(kw in combined for kw in keywords):
                matched.append(category)

        return "; ".join(matched[:3]) if matched else "General software engineering"
