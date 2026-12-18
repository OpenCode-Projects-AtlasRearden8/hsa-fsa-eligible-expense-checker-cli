# HSA/FSA Eligible Expense Checker

A Python CLI tool that verifies whether an expense is HSA/FSA-eligible against 
current IRS Publication 502 rules, outputs a verdict with citation, and saves 
history. Features a configurable OpenAI-compatible endpoint (default: Ollama) 
for custom expense queries.

## Usage

```bash
# Basic eligibility check
hsa-check "doctor visit copay"

# Check with AI-enhanced analysis
hsa-check "massage therapy" --ai

# Use custom AI endpoint
hsa-check "chiropractic adjustment" --endpoint http://localhost:1234 --model mistral

# Show check history
hsa-check --history

# Show last 10 history entries
hsa-check --history --limit 10

# Custom database path
hsa-check "prescription medication" --db /path/to/history.db
```

## Installation

```bash
# Install from source
git clone https://github.com/AsdaleDynamics/hsa-fsa-eligible-expense-checker-cli.git
cd hsa-fsa-eligible-expense-checker-cli

# Install with pip
pip install -e .

# Or run directly
python hsa_check.py "expense description"
```

## Features

- **IRS Pub 502 verification**: Checks expenses against a maintained list of eligible/ineligible categories
- **AI-enhanced analysis**: Optional querying via OpenAI-compatible endpoints (Ollama by default)
- **History tracking**: Saves all eligibility checks to a local SQLite database
- **No API keys required**: Defaults to local Ollama; fully functional offline
- **Configurable**: Endpoint and model can be customized via CLI flags or environment variables
- **Cross-platform**: Python 3.9+ compatible

## Configuration

The tool uses local Ollama by default. To use a different OpenAI-compatible endpoint:

```bash
# Via CLI
hsa-check "dental cleaning" --endpoint http://localhost:1234 --model mistral

# Via environment variables
export HSA_CHECK_AI_ENDPOINT=http://localhost:1234
export HSA_CHECK_AI_MODEL=mistral
hsa-check "expense description"
```

Environment variables:
- `HSA_CHECK_AI_ENDPOINT` - OpenAI-compatible API endpoint (default: http://localhost:11434)
- `HSA_CHECK_AI_MODEL` - Model name (default: llama3.2)
- `HSA_CHECK_DB` - Path to history database (default: ~/.hsa_check_history.db)

## Requirements

- Python 3.9 or higher
- `requests` library (included in the package)
- Optional: Ollama or other OpenAI-compatible server for AI features

## Development

```bash
# Run tests
pytest

# Run with verbose output
pytest -v

# Check coverage
pytest --cov=hsa_check
```