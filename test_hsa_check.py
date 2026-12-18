#!/usr/bin/env python3
"""
Tests for HSA/FSA Eligible Expense Checker
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from hsa_check import (
    EligibilityChecker, 
    HistoryDB, 
    ExpenseCheck, 
    AIClient,
    build_ai_prompt,
    format_result
)


class TestEligibilityChecker:
    """Tests for the eligibility checking logic."""
    
    @pytest.fixture
    def checker(self):
        return EligibilityChecker()
    
    def test_eligible_medical_services(self, checker):
        result = checker.check("doctor visit copay")
        assert result.eligible is True
        assert result.category == "medical_services"
        assert "IRS Pub 502" in result.citation
    
    def test_eligible_prescription_drugs(self, checker):
        result = checker.check("prescription medication")
        assert result.eligible is True
        assert result.category == "prescription_drugs"
    
    def test_eligible_dental(self, checker):
        result = checker.check("dental cleaning")
        assert result.eligible is True
        assert result.category == "dental"
    
    def test_eligible_vision(self, checker):
        result = checker.check("eye exam and glasses")
        assert result.eligible is True
        assert result.category == "vision"
    
    def test_eligible_mental_health(self, checker):
        result = checker.check("therapy session")
        assert result.eligible is True
        assert result.category == "mental_health"
    
    def test_eligible_hospital(self, checker):
        result = checker.check("emergency room visit")
        assert result.eligible is True
        assert result.category == "hospital"
    
    def test_eligible_lab_tests(self, checker):
        result = checker.check("blood test and MRI")
        assert result.eligible is True
        assert result.category == "lab_tests"
    
    def test_eligible_medical_equipment(self, checker):
        result = checker.check("wheelchair rental")
        assert result.eligible is True
        assert result.category == "medical_equipment"
    
    def test_eligible_transportation(self, checker):
        result = checker.check("ambulance transport")
        assert result.eligible is True
        assert result.category == "transportation"
    
    def test_ineligible_cosmetic(self, checker):
        result = checker.check("cosmetic surgery botox")
        assert result.eligible is False
        assert result.category == "ineligible_cosmetic"
    
    def test_ineligible_general_health(self, checker):
        result = checker.check("gym membership vitamins")
        assert result.eligible is False
        assert result.category == "ineligible_general_health"
    
    def test_ineligible_personal_care(self, checker):
        result = checker.check("toothpaste and soap")
        assert result.eligible is False
        assert result.category == "ineligible_personal"
    
    def test_ineligible_life_insurance(self, checker):
        result = checker.check("life insurance premium")
        assert result.eligible is False
        assert result.category == "ineligible_insurance"
    
    def test_unknown_expense(self, checker):
        result = checker.check("random unknown expense xyz")
        assert result.eligible is False
        assert result.category == "unknown"
        assert "No matching category" in result.citation
    
    def test_case_insensitive(self, checker):
        result1 = checker.check("DOCTOR VISIT")
        result2 = checker.check("doctor visit")
        assert result1.eligible == result2.eligible
        assert result1.category == result2.category
    
    def test_timestamp_format(self, checker):
        result = checker.check("doctor visit")
        from datetime import datetime
        datetime.fromisoformat(result.timestamp)


class TestHistoryDB:
    """Tests for the history database."""
    
    @pytest.fixture
    def db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = Path(f.name)
        yield HistoryDB(db_path)
        os.unlink(db_path)
    
    def test_add_and_retrieve(self, db):
        check = ExpenseCheck(
            expense="doctor visit",
            eligible=True,
            category="medical_services",
            citation="IRS Pub 502: Medical Expenses",
            timestamp="2024-01-15T10:30:00"
        )
        db.add(check)
        
        history = db.get_all(limit=10)
        assert len(history) == 1
        assert history[0].expense == "doctor visit"
        assert history[0].eligible is True
        assert history[0].category == "medical_services"
    
    def test_multiple_entries(self, db):
        checks = [
            ExpenseCheck("doctor visit", True, "medical_services", "cite1", "2024-01-15T10:30:00"),
            ExpenseCheck("vitamins", False, "ineligible_general_health", "cite2", "2024-01-15T11:00:00"),
            ExpenseCheck("dental cleaning", True, "dental", "cite3", "2024-01-15T12:00:00"),
        ]
        for check in checks:
            db.add(check)
        
        history = db.get_all(limit=10)
        assert len(history) == 3
        assert history[0].expense == "dental cleaning"
        assert history[1].expense == "vitamins"
        assert history[2].expense == "doctor visit"
    
    def test_limit(self, db):
        for i in range(25):
            check = ExpenseCheck(f"expense {i}", True, "medical_services", "cite", f"2024-01-15T10:{i:02d}:00")
            db.add(check)
        
        history = db.get_all(limit=10)
        assert len(history) == 10
    
    def test_ai_enhanced_storage(self, db):
        check = ExpenseCheck(
            expense="massage therapy",
            eligible=False,
            category="ineligible_general_health",
            citation="IRS Pub 502",
            timestamp="2024-01-15T10:30:00",
            ai_enhanced=True,
            ai_response="AI says maybe with prescription"
        )
        db.add(check)
        
        history = db.get_all(limit=10)
        assert history[0].ai_enhanced is True
        assert history[0].ai_response == "AI says maybe with prescription"


class TestExpenseCheck:
    """Tests for the ExpenseCheck dataclass."""
    
    def test_dataclass_creation(self):
        check = ExpenseCheck(
            expense="test",
            eligible=True,
            category="test_cat",
            citation="test cite",
            timestamp="2024-01-15T10:30:00"
        )
        assert check.expense == "test"
        assert check.eligible is True
        assert check.ai_enhanced is False
        assert check.ai_response == ""
    
    def test_ai_fields(self):
        check = ExpenseCheck(
            expense="test",
            eligible=True,
            category="test_cat",
            citation="test cite",
            timestamp="2024-01-15T10:30:00",
            ai_enhanced=True,
            ai_response="AI analysis"
        )
        assert check.ai_enhanced is True
        assert check.ai_response == "AI analysis"


class TestAIPrompt:
    """Tests for AI prompt building."""
    
    def test_build_ai_prompt(self):
        check = ExpenseCheck(
            expense="massage therapy",
            eligible=False,
            category="ineligible_general_health",
            citation="IRS Pub 502: General Health",
            timestamp="2024-01-15T10:30:00"
        )
        prompt = build_ai_prompt("massage therapy", check)
        
        assert "massage therapy" in prompt
        assert "ineligible_general_health" in prompt
        assert "VERDICT:" in prompt
        assert "REASONING:" in prompt
        assert "CITATION:" in prompt
        assert "ADVICE:" in prompt


class TestFormatResult:
    """Tests for result formatting."""
    
    def test_format_eligible(self):
        check = ExpenseCheck(
            expense="doctor visit",
            eligible=True,
            category="medical_services",
            citation="IRS Pub 502: Medical Expenses",
            timestamp="2024-01-15T10:30:00"
        )
        output = format_result(check)
        assert "✓ ELIGIBLE" in output
        assert "doctor visit" in output
        assert "Medical Services" in output
    
    def test_format_ineligible(self):
        check = ExpenseCheck(
            expense="vitamins",
            eligible=False,
            category="ineligible_general_health",
            citation="IRS Pub 502: General Health",
            timestamp="2024-01-15T10:30:00"
        )
        output = format_result(check)
        assert "✗ INELIGIBLE" in output
        assert "vitamins" in output
    
    def test_format_unknown(self):
        check = ExpenseCheck(
            expense="random thing",
            eligible=False,
            category="unknown",
            citation="No matching category",
            timestamp="2024-01-15T10:30:00"
        )
        output = format_result(check)
        assert "? UNKNOWN" in output
    
    def test_format_with_ai(self):
        check = ExpenseCheck(
            expense="massage therapy",
            eligible=False,
            category="ineligible_general_health",
            citation="IRS Pub 502",
            timestamp="2024-01-15T10:30:00"
        )
        ai_response = "VERDICT: UNCERTAIN\nREASONING: May be eligible with prescription"
        output = format_result(check, ai_response)
        assert "AI-Enhanced Analysis" in output
        assert "UNCERTAIN" in output


class TestAIClient:
    """Tests for the AI client with mocking."""
    
    def test_init_defaults(self):
        client = AIClient()
        assert client.base_url == "http://localhost:11434"
        assert client.model == "llama3.2"
        assert client.api_url == "http://localhost:11434/api/generate"
    
    def test_init_custom(self):
        client = AIClient(base_url="http://custom:8080", model="mistral")
        assert client.base_url == "http://custom:8080"
        assert client.model == "mistral"
        assert client.api_url == "http://custom:8080/api/generate"
    
    @patch('hsa_check.requests.get')
    def test_is_available_true(self, mock_get):
        mock_get.return_value.status_code = 200
        client = AIClient()
        assert client.is_available() is True
        mock_get.assert_called_once_with("http://localhost:11434/api/tags", timeout=5)
    
    @patch('hsa_check.requests.get')
    def test_is_available_false(self, mock_get):
        from requests.exceptions import RequestException
        mock_get.side_effect = RequestException("Connection refused")
        client = AIClient()
        assert client.is_available() is False
    
    @patch('hsa_check.requests.post')
    def test_query_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "AI analysis result"}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        client = AIClient()
        result = client.query("test prompt")
        
        assert result == "AI analysis result"
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert args[0] == "http://localhost:11434/api/generate"
        assert kwargs["json"]["model"] == "llama3.2"
        assert kwargs["json"]["prompt"] == "test prompt"
        assert kwargs["json"]["stream"] is False
    
    @patch('hsa_check.requests.post')
    def test_query_failure(self, mock_post):
        from requests.exceptions import RequestException
        mock_post.side_effect = RequestException("Connection error")
        
        client = AIClient()
        result = client.query("test prompt")
        
        assert result is None


# Integration test for the main module
class TestIntegration:
    """Integration tests using the CLI."""
    
    def _run_cli(self, *args):
        import subprocess
        import sys
        return subprocess.run([sys.executable, "-m", "hsa_check", *args],
                            capture_output=True, text=True)
    
    def test_cli_help(self):
        result = self._run_cli("--help")
        assert result.returncode == 0
        assert "HSA/FSA expense eligibility" in result.stdout
    
    def test_cli_version(self):
        result = self._run_cli("--version")
        assert result.returncode == 0
        assert "1.0.0" in result.stdout
    
    def test_cli_basic_check(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            result = self._run_cli("doctor visit", "--db", db_path)
            assert result.returncode == 0
            assert "ELIGIBLE" in result.stdout
            assert "doctor visit" in result.stdout
        finally:
            os.unlink(db_path)
    
    def test_cli_history(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            self._run_cli("doctor visit", "--db", db_path)
            self._run_cli("vitamins", "--db", db_path)
            
            result = self._run_cli("--history", "--db", db_path)
            assert result.returncode == 0
            assert "doctor visit" in result.stdout
            assert "vitamins" in result.stdout
        finally:
            os.unlink(db_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])