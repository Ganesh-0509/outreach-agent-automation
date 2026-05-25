# Outreach Agent Automation

**Multi-agent intelligence system for hyper-personalized cold emails and LinkedIn outreach**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://python.org)
[![Node.js 18+](https://img.shields.io/badge/node-%3E%3D18-green)](https://nodejs.org)
[![FastAPI](https://img.shields.io/badge/fastapi-0.115%2B-009485)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/react-18-61dafb)](https://react.dev)

## Overview

Outreach Agent Automation is an intelligent prospecting system that leverages multi-agent AI to research companies and generate hyper-personalized outreach messages. The system combines:

- **Research Agent**: Deep company analysis using web search and project intelligence
- **Mapper Agent**: Personality and communication style mapping
- **Verifier Agent**: Quality assurance and compliance checking
- **Writer Agent**: Personalized message generation
- **CLI Interface**: Command-line tool for batch and single prospect processing
- **Web Dashboard**: Real-time monitoring and message management interface

## Features

✅ **Single prospect research** — Deep dive into companies with `outreach run COMPANY`  
✅ **Batch processing** — Process multiple prospects from CSV files  
✅ **Portfolio intelligence** — Load project context for richer personalization  
✅ **Multi-LLM support** — OpenAI, Anthropic, and other providers  
✅ **History tracking** — View past outreach and performance metrics  
✅ **Quality review** — Manual verification before sending messages  
✅ **Web dashboard** — React-based UI for managing campaigns  

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Node.js 18 or higher
- API keys for LLM providers (OpenAI, Anthropic, etc.)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Ganesh-0509/outreach-agent-automation.git
   cd outreach-agent-automation
   ```

2. **Set up Python backend**
   ```bash
   # Create virtual environment
   python -m venv venv
   
   # Activate (Windows)
   venv\Scripts\activate
   # or (macOS/Linux)
   source venv/bin/activate
   
   # Install dependencies
   pip install -e .
   ```

3. **Set up frontend**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

4. **Configure environment**
   ```bash
   # Create .env file with your API keys
   cp .env.example .env
   # Edit .env with your settings
   ```

5. **Load configuration**
   ```bash
   # Copy your config file
   cp config.yaml.example config.yaml
   
   # Load companies for outreach
   cp companies.csv.example companies.csv
   ```

### Usage

#### CLI Commands

**Research a single company:**
```bash
outreach run "Acme Corporation"
```

**Batch process from CSV:**
```bash
outreach batch prospects.csv
```

**Review pending messages:**
```bash
outreach review
```

**View outreach history:**
```bash
outreach history
```

**Load project intelligence:**
```bash
outreach portfolio scan
```

**Manage configuration:**
```bash
outreach config show
outreach config set key value
```

#### Web Dashboard

**Start the development server:**
```bash
# Terminal 1: Python backend
python -m uvicorn src.api.main:app --reload --port 8000

# Terminal 2: React frontend (from frontend/ directory)
npm run dev
```

Visit `http://localhost:5173` to access the dashboard.

## Project Structure

```
outreach-agent/
├── src/                          # Python backend
│   ├── agents/                   # AI agent implementations
│   │   ├── research.py          # Company research agent
│   │   ├── mapper.py            # Personality mapping agent
│   │   ├── verifier.py          # Quality verification agent
│   │   └── writer.py            # Message generation agent
│   ├── api/                      # FastAPI endpoints
│   ├── cli/                      # CLI commands
│   ├── db/                       # Database models
│   ├── graph/                    # LangGraph workflows
│   ├── llm/                      # LLM integrations
│   ├── models/                   # Data models
│   ├── utils/                    # Utilities
│   └── main.py                   # CLI entry point
├── frontend/                      # React web dashboard
│   ├── src/
│   │   ├── components/           # React components
│   │   ├── pages/                # Page components
│   │   └── App.tsx              # Main app
│   ├── public/                   # Static assets
│   └── vite.config.ts           # Vite configuration
├── tests/                        # Test suite
├── data/
│   ├── intelligence/             # Project intelligence files
│   ├── prompts/                  # Agent prompts (Jinja2 templates)
│   └── examples/                 # Example data
├── pyproject.toml               # Python dependencies
└── frontend/package.json        # Node dependencies
```

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# LLM Providers
OPENAI_API_KEY=sk_...
ANTHROPIC_API_KEY=sk_...

# Database
DATABASE_URL=sqlite:///./outreach.db

# Feature flags
ENABLE_VERIFICATION=true
ENABLE_LOGGING=true

# API Configuration
API_PORT=8000
API_HOST=0.0.0.0
```

### Config File (`config.yaml`)

```yaml
agents:
  research:
    max_sources: 5
    timeout: 30
  writer:
    max_tokens: 500
    temperature: 0.7

email:
  sender: "your-email@example.com"
  template: "professional"

linkedin:
  template: "connection-request"
```

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Linting and Format Checking

```bash
# Using ruff (recommended)
ruff check src/
ruff format src/

# Or black + isort
black src/
isort src/
```

### Building the Frontend

```bash
cd frontend
npm run build
```

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

Key endpoints:
- `POST /api/research` — Start research on a company
- `POST /api/generate` — Generate outreach message
- `GET /api/history` — Retrieve outreach history
- `POST /api/verify` — Verify message quality

## Architecture

The system uses a multi-agent architecture coordinated by LangGraph:

```
Research Agent → Mapper Agent → Writer Agent → Verifier Agent
     ↓               ↓              ↓               ↓
  Web Search    Personality    Message Gen.    Quality Check
  Web Scrape     Analysis        LLM Call      Compliance
```

Each agent can operate independently or be chained in a workflow. The system stores results in SQLite and provides a REST API for integration.

## Performance

- **Average research time**: 15-30 seconds per company
- **Batch processing**: 50-100 prospects in ~5-10 minutes
- **Success rate**: 95%+ quality messages

## Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes and write tests
3. Run tests and linting: `pytest && ruff check src/`
4. Commit with clear messages: `git commit -m "feat: add new feature"`
5. Push and create a Pull Request

## Troubleshooting

### Python environment issues
```bash
# Ensure correct Python version
python --version  # Should be 3.11+

# Recreate virtual environment
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -e .
```

### Frontend won't start
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run dev
```

### LLM API errors
- Verify API keys in `.env` file
- Check rate limits on your LLM provider account
- Review logs in `logs/` directory

### Database errors
```bash
# Reset database
rm outreach.db
# Restart application to recreate schema
```

## License

MIT License - See [LICENSE](LICENSE) file for details.

## Contact

For questions or support, contact: ganesh957kumar@gmail.com

---

**Built with** ❤️ **by the Outreach Intelligence Team**
