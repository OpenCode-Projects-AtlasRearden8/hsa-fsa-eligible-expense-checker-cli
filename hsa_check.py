#!/usr/bin/env python3
"""
HSA/FSA Eligible Expense Checker CLI

A command-line tool that verifies whether an expense is HSA/FSA-eligible 
against the current IRS Publication 502 list, outputs a verdict with 
citation, and saves history. Features a configurable OpenAI-compatible 
endpoint (default: Ollama) for custom expense queries.

Copyright (c) 2026 Asdale Dynamics, LLC

For educational purposes only. Not tax advice or medical advice. 
Consult a qualified tax professional for your specific situation.
"""

import argparse
import os
import sys
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
from dataclasses import dataclass
import requests
from requests.exceptions import RequestException


# IRS Pub 502 eligible expense categories (simplified for demo)
# In a production version, this would be fetched from IRS or maintained as a data file
IRS_PUB_502_CATEGORIES = {
    "medical_services": {
        "keywords": ["doctor", "physician", "surgeon", "specialist", "consultation", "visit", "exam", "checkup"],
        "citation": "IRS Pub 502: Medical and Dental Expenses - Amounts paid for diagnosis, cure, mitigation, treatment, or prevention of disease",
        "eligible": True
    },
    "prescription_drugs": {
        "keywords": ["prescription", "rx", "medication", "drug", "medicine", "pharmacy"],
        "citation": "IRS Pub 502: Prescription Drugs and Insulin - Only drugs that require a prescription",
        "eligible": True
    },
    "dental": {
        "keywords": ["dental", "dentist", "teeth", "orthodontist", "braces", "crown", "filling", "cleaning", "extraction"],
        "citation": "IRS Pub 502: Dental Treatment - Amounts paid for prevention and alleviation of dental disease",
        "eligible": True
    },
    "vision": {
        "keywords": ["vision", "eye", "optometrist", "ophthalmologist", "glasses", "contacts", "contact lenses", "lasik"],
        "citation": "IRS Pub 502: Eye Exams, Eyeglasses, and Contact Lenses - Amounts paid for eye exams and corrective lenses",
        "eligible": True
    },
    "mental_health": {
        "keywords": ["therapy", "counseling", "psychologist", "psychiatrist", "mental health", "therapist"],
        "citation": "IRS Pub 502: Psychiatric Care - Amounts paid for psychiatric care",
        "eligible": True
    },
    "hospital": {
        "keywords": ["hospital", "inpatient", "emergency room", "er", "surgery", "operation"],
        "citation": "IRS Pub 502: Hospital Services - Amounts paid for inpatient hospital care",
        "eligible": True
    },
    "lab_tests": {
        "keywords": ["lab", "laboratory", "blood test", "x-ray", "mri", "ct scan", "ultrasound", "diagnostic"],
        "citation": "IRS Pub 502: Laboratory Fees - Amounts paid for laboratory fees that are part of medical care",
        "eligible": True
    },
    "medical_equipment": {
        "keywords": ["wheelchair", "crutches", "hearing aid", "prosthetic", "oxygen", "cpap", "glucose monitor", "blood pressure"],
        "citation": "IRS Pub 502: Medical Equipment and Supplies - Amounts paid for medical equipment and supplies",
        "eligible": True
    },
    "transportation": {
        "keywords": ["ambulance", "medical transport", "mileage", "parking", "tolls", "transportation"],
        "citation": "IRS Pub 502: Transportation - Amounts paid for transportation primarily for and essential to medical care",
        "eligible": True
    },
    "insurance_premiums": {
        "keywords": ["insurance premium", "health insurance", "long-term care insurance", "medicare"],
        "citation": "IRS Pub 502: Insurance Premiums - Certain insurance premiums may be deductible",
        "eligible": True
    },
    "ineligible_cosmetic": {
        "keywords": ["cosmetic", "plastic surgery", "botox", "facelift", "liposuction", "tummy tuck", "teeth whitening"],
        "citation": "IRS Pub 502: Cosmetic Surgery - Generally not deductible unless for deformity from congenital abnormality, injury, or disease",
        "eligible": False
    },
    "ineligible_general_health": {
        "keywords": ["vitamins", "supplements", "gym", "fitness", "health club", "weight loss", "diet", "nutritionist", "massage", "spa"],
        "citation": "IRS Pub 502: General Health Expenses - Expenses for general health (vitamins, gym memberships, weight loss programs) are not deductible unless for specific disease treatment",
        "eligible": False
    },
    "ineligible_personal": {
        "keywords": ["toothpaste", "toothbrush", "soap", "shampoo", "deodorant", "personal care", "hygiene"],
        "citation": "IRS Pub 502: Personal Care Items - Toiletries and personal care items are not medical expenses",
        "eligible": False
    },
    "ineligible_insurance": {
        "keywords": ["life insurance", "disability insurance", "accident insurance"],
        "citation": "IRS Pub 502: Life Insurance and Disability Insurance - Premiums for life insurance and disability insurance are not deductible",
        "eligible": False
    }
}


@dataclass
class ExpenseCheck:
    """Record of an expense eligibility check."""
    expense: str
    eligible: bool
    category: str
    citation: str
    timestamp: str
    ai_enhanced: bool = False
    ai_response: str = ""


class HistoryDB:
    """SQLite database for storing expense check history."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense TEXT NOT NULL,
                    eligible INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    citation TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    ai_enhanced INTEGER DEFAULT 0,
                    ai_response TEXT DEFAULT ''
                )
            """)
            conn.commit()
    
    def add(self, check: ExpenseCheck) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO history (expense, eligible, category, citation, timestamp, ai_enhanced, ai_response)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (check.expense, int(check.eligible), check.category, check.citation, 
                  check.timestamp, int(check.ai_enhanced), check.ai_response))
            conn.commit()
            return cursor.lastrowid
    
    def get_all(self, limit: int = 50) -> List[ExpenseCheck]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM history ORDER BY timestamp DESC LIMIT ?
            """, (limit,)).fetchall()
            return [ExpenseCheck(
                expense=row["expense"],
                eligible=bool(row["eligible"]),
                category=row["category"],
                citation=row["citation"],
                timestamp=row["timestamp"],
                ai_enhanced=bool(row["ai_enhanced"]),
                ai_response=row["ai_response"]
            ) for row in rows]


class EligibilityChecker:
    """Checks expense eligibility against IRS Pub 502 categories."""
    
    def __init__(self):
        self.categories = IRS_PUB_502_CATEGORIES
    
    def check(self, expense: str) -> ExpenseCheck:
        """Check if an expense is HSA/FSA eligible."""
        expense_lower = expense.lower()
        
        # Check each category for keyword matches
        best_match = None
        best_score = 0
        
        for category_name, category_data in self.categories.items():
            score = sum(1 for keyword in category_data["keywords"] if keyword in expense_lower)
            if score > best_score or (score == best_score and best_match and not category_data["eligible"] and best_match[1]["eligible"]):
                best_score = score
                best_match = (category_name, category_data)
        
        if best_match and best_score > 0:
            category_name, category_data = best_match
            return ExpenseCheck(
                expense=expense,
                eligible=category_data["eligible"],
                category=category_name,
                citation=category_data["citation"],
                timestamp=datetime.now().isoformat()
            )
        
        # No match found - default to unknown
        return ExpenseCheck(
            expense=expense,
            eligible=False,
            category="unknown",
            citation="IRS Pub 502: No matching category found. Expense may require professional tax advice.",
            timestamp=datetime.now().isoformat()
        )


class AIClient:
    """Client for OpenAI-compatible endpoints (Ollama, LM Studio, etc.)."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_url = f"{self.base_url}/api/generate"
    
    def query(self, prompt: str, timeout: int = 30) -> Optional[str]:
        """Query the AI model for an enhanced eligibility assessment."""
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9
                }
            }
            response = requests.post(self.api_url, json=payload, timeout=timeout)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "").strip()
        except RequestException as e:
            return None
    
    def is_available(self) -> bool:
        """Check if the AI endpoint is reachable."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except RequestException:
            return False


def build_ai_prompt(expense: str, basic_result: ExpenseCheck) -> str:
    """Build a prompt for AI-enhanced eligibility checking."""
    return f"""You are a tax expert specializing in HSA/FSA eligibility under IRS Publication 502.

Expense to evaluate: "{expense}"

Basic keyword-based check result:
- Category: {basic_result.category}
- Eligible: {basic_result.eligible}
- Citation: {basic_result.citation}

Please provide a more nuanced analysis considering:
1. Specific IRS Pub 502 rules and exceptions
2. Whether a prescription or letter of medical necessity might change eligibility
3. Any recent IRS guidance or court cases relevant to this expense
4. Practical advice for the account holder

Respond in this format:
VERDICT: [ELIGIBLE/INELIGIBLE/UNCERTAIN]
REASONING: [2-3 sentences explaining the reasoning]
CITATION: [Specific IRS Pub 502 section or guidance]
ADVICE: [Practical next steps for the user]"""


def format_result(check: ExpenseCheck, ai_response: Optional[str] = None) -> str:
    """Format the eligibility check result for display."""
    status = "✓ ELIGIBLE" if check.eligible else "✗ INELIGIBLE"
    if check.category == "unknown":
        status = "? UNKNOWN"
    
    lines = [
        f"\n{'='*60}",
        f"HSA/FSA Eligibility Check",
        f"{'='*60}",
        f"Expense: {check.expense}",
        f"Verdict: {status}",
        f"Category: {check.category.replace('_', ' ').title()}",
        f"Citation: {check.citation}",
        f"Checked: {check.timestamp}",
    ]
    
    if ai_response:
        lines.extend([
            f"\n--- AI-Enhanced Analysis ---",
            ai_response
        ])
    
    lines.append(f"{'='*60}\n")
    return "\n".join(lines)


def main():
    # Display educational disclaimer
    print("HSA/FSA Eligible Expense Checker")
    print("Education purposes only - not tax or medical advice")
    print("See IRS Publication 502 for official guidance\n")
    
    parser = argparse.ArgumentParser(
        description="Check HSA/FSA expense eligibility against IRS Pub 502",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  hsa-check "doctor visit copay"
  hsa-check "massage therapy" --ai
  hsa-check "vitamins" --ai --model llama3.2
  hsa-check --history
  hsa-check --history --limit 10
        """
    )
    
    parser.add_argument("expense", nargs="?", help="Expense description to check")
    parser.add_argument("--ai", action="store_true", help="Use AI-enhanced analysis (requires Ollama or compatible endpoint)")
    parser.add_argument("--endpoint", default=os.environ.get("HSA_CHECK_AI_ENDPOINT", "http://localhost:11434"),
                        help="OpenAI-compatible API endpoint (default: http://localhost:11434)")
    parser.add_argument("--model", default=os.environ.get("HSA_CHECK_AI_MODEL", "llama3.2"),
                        help="Model name for AI endpoint (default: llama3.2)")
    parser.add_argument("--history", action="store_true", help="Show check history")
    parser.add_argument("--limit", type=int, default=20, help="Number of history entries to show (default: 20)")
    parser.add_argument("--db", default=os.environ.get("HSA_CHECK_DB", str(Path.home() / ".hsa_check_history.db")),
                        help="Path to history database (default: ~/.hsa_check_history.db)")
    parser.add_argument("--version", action="version", version="hsa-check 1.0.0")
    
    args = parser.parse_args()
    
    # Initialize components
    db = HistoryDB(Path(args.db))
    checker = EligibilityChecker()
    
    # Handle history command
    if args.history:
        history = db.get_all(limit=args.limit)
        if not history:
            print("No history found.")
            return 0
        
        print(f"\n{'='*60}")
        print(f"HSA/FSA Check History (last {len(history)} entries)")
        print(f"{'='*60}")
        for check in history:
            status = "✓" if check.eligible else "✗"
            ai_marker = " [AI]" if check.ai_enhanced else ""
            print(f"{status} {check.timestamp[:19]} | {check.expense[:40]:40} | {check.category}{ai_marker}")
        print(f"{'='*60}\n")
        return 0
    
    # Require expense argument for checks
    if not args.expense:
        parser.print_help()
        return 1
    
    # Perform basic check
    result = checker.check(args.expense)
    
    # AI-enhanced check if requested
    ai_response = None
    if args.ai:
        ai_client = AIClient(base_url=args.endpoint, model=args.model)
        if ai_client.is_available():
            prompt = build_ai_prompt(args.expense, result)
            ai_response = ai_client.query(prompt)
            if ai_response:
                result.ai_enhanced = True
                result.ai_response = ai_response
        else:
            print("Warning: AI endpoint not available. Falling back to basic check.", file=sys.stderr)
    
    # Save to history
    db.add(result)
    
    # Display result
    print(format_result(result, ai_response))
    
    return 0


if __name__ == "__main__":
    sys.exit(main())