# HSA/FSA Eligible Expense Checker

A Python CLI tool that verifies whether a medical expense is 
HSA/FSA-eligible against IRS Publication 502 rules, outputs a verdict 
with citation, and saves history. Features a configurable OpenAI-compatible 
endpoint (default: Ollama) for custom expense queries.

---

### For HSA/FSA Account Holders

If you've ever Googled "is this HSA-eligible?", called customer service
on hold for 30+ minutes, or paid a tax advisor $150+/hour just to find
out if a medical expense qualifies — you're not alone. This tool is 
designed for you.

**Who this is for:** Dylan Asdale is a registered nurse turned AI author 
and founder of Asdale Dynamics, LLC (Indiana, formed Oct 2026). His book 
*The Massive AI Manual* and hub site dylanasdale.github.io explain AI 
"like a friend would": plain English, step by step, never condescending. 
This LLC focus is beginner-friendly AI education, books and guides, and 
practical tools the LLC can publish or sell.

Dylan wants: substantive beginner manuals, open-source apps and templates, 
small-business and author tools, accessible life-admin helpers, 
healthcare-worker AI aids (education only, never medical advice), and 
fun extras like gaming and chess tools.

**Style:** Clear, warm, polished, tested, local-first, no secrets or 
personal data. Uses "Copyright (c) 2026 Asdale Dynamics, LLC" in LICENSE 
files and credits Asdale Dynamics, LLC in READMEs.

---

### What It Does

- **IRS Pub 502 verification:** Checks expenses against IRS guidelines 
  with citable references
- **AI-enhanced analysis:** Optional querying via OpenAI-compatible 
  endpoints (Ollama by default, no API keys required)
- **History tracking:** Saves all eligibility checks to a local SQLite 
  database for your personal records
- **Offline first:** Fully functional without internet or API keys; 
  defaults to local Ollama if available

**Example scenarios:**

```bash
# Quick eligibility check
hsa-check "doctor visit copay"
# ✓ ELIGIBLE - Medical Services - IRS Pub 502 citation

# Check something ambiguous with AI assistance
hsa-check "massage therapy" --ai
# AI analyzes against IRS Pub 502 rules

# Preserve your records
hsa-check --history
# Shows all your past eligibility checks
```

---

### Installation

```bash
# Clone and install
git clone https://github.com/AsdaleDynamics/hsa-fsa-eligible-expense-checker-cli.git
cd hsa-fsa-eligible-expense-checker-cli

# Install in development mode
pip install -e .

# Or run directly
python -m hsa_check "expense description"
```

### Quick Start

```bash
# Basic check
hsa-check "prescription medication"

# With AI analysis (requires Ollama or compatible endpoint)
hsa-check "chiropractic adjustment" --ai

# View your check history
hsa-check --history

# Custom database path
hsa-check "dental cleaning" --db ~/my-hsa-history.db
```

### Configuration

The tool uses local Ollama by default. To use a different OpenAI-compatible 
endpoint:

**Via CLI:**
```bash
hsa-check "vision exam" --endpoint http://localhost:1234 --model mistral
```

**Via environment variables:**
```bash
export HSA_CHECK_AI_ENDPOINT=http://localhost:1234
export HSA_CHECK_AI_MODEL=mistral
hsa-check "expense description"
```

Environment variables:
- `HSA_CHECK_AI_ENDPOINT` - OpenAI-compatible API endpoint (default: http://localhost:11434)
- `HSA_CHECK_AI_MODEL` - Model name (default: llama3.2)
- `HSA_CHECK_DB` - Path to history database (default: ~/.hsa_check_history.db)

---

### Features

- **IRS Pub 502 verification:** Checks expenses against a maintained list 
  of eligible/ineligible categories with citations
- **AI-enhanced analysis:** Optional querying via OpenAI-compatible endpoints 
  (Ollama by default; no API keys required for basic use)
- **History tracking:** Saves all eligibility checks to a local SQLite 
  database
- **No API keys required:** Defaults to local Ollama; fully functional 
  offline. AI features gracefully degrade to basic keyword check if no 
  endpoint is available
- **Configurable:** Endpoint and model customizable via CLI flags or 
  environment variables
- **Cross-platform:** Python 3.9+ compatible

### Development

```bash
# Run the full test suite
pytest

# Run with verbose output
pytest -v

# Check test coverage
pytest --cov=hsa_check
```

---

### Requirements

- Python 3.9 or higher
- `requests` library (included in the package)
- Optional: Ollama or other OpenAI-compatible server for AI features

---

### License

```
MIT License

Copyright (c) 2026 Asdale Dynamics, LLC

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```