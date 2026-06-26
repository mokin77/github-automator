"""Unit tests for repo naming utilities."""

import pytest

from app.repos.utils import (
	current_school_year,
	generate_repo_name,
	generate_repo_names,
	parse_repo_name,
	validate_repo_name,
)


class TestCurrentSchoolYear:
	"""Tests for current_school_year function."""

	def test_september_to_july_uses_starting_year(self, mocker) -> None:
		"""Sep-Jul should map to the starting year (e.g., Sep 2025-Jul 2026 = '25')."""
		# Mock date for September 2025
		mock_date = mocker.patch("app.repos.utils.date")
		mock_date.today.return_value = type("MockDate", (), {"year": 2025, "month": 9})()
		mock_date.side_effect = lambda *args, **kw: type("MockDate", (), {"year": 2025, "month": 9})()
		
		assert current_school_year() == "25"

	def test_january_to_july_uses_previous_year(self, mocker) -> None:
		"""Jan-Jul should map to previous year (e.g., Jan 2026-Jul 2026 = '25')."""
		mock_date = mocker.patch("app.repos.utils.date")
		mock_date.today.return_value = type("MockDate", (), {"year": 2026, "month": 1})()
		
		assert current_school_year() == "25"

	def test_august_uses_current_year(self, mocker) -> None:
		"""Aug onwards should use current year (e.g., Aug 2025 = '25')."""
		mock_date = mocker.patch("app.repos.utils.date")
		mock_date.today.return_value = type("MockDate", (), {"year": 2025, "month": 8})()
		
		assert current_school_year() == "25"

	def test_july_uses_previous_year(self, mocker) -> None:
		"""July should use previous year (e.g., Jul 2026 = '25')."""
		mock_date = mocker.patch("app.repos.utils.date")
		mock_date.today.return_value = type("MockDate", (), {"year": 2026, "month": 7})()
		
		assert current_school_year() == "25"


class TestGenerateRepoName:
	"""Tests for generate_repo_name function."""

	def test_basic_repo_name(self) -> None:
		"""Generate basic repo name with all components."""
		assert generate_repo_name("SEB", "26", 1) == "SEB-26-G01"

	def test_zero_padded_group_number(self) -> None:
		"""Group numbers should be zero-padded to 2 digits."""
		assert generate_repo_name("SEB", "26", 1) == "SEB-26-G01"
		assert generate_repo_name("SEB", "26", 9) == "SEB-26-G09"
		assert generate_repo_name("SEB", "26", 10) == "SEB-26-G10"
		assert generate_repo_name("SEB", "26", 99) == "SEB-26-G99"

	def test_different_course_codes(self) -> None:
		"""Different course codes should work."""
		assert generate_repo_name("CS", "25", 1) == "CS-25-G01"
		assert generate_repo_name("MATH", "25", 1) == "MATH-25-G01"
		assert generate_repo_name("DATA-SCI", "26", 5) == "DATA-SCI-26-G05"


class TestGenerateRepoNames:
	"""Tests for generate_repo_names function."""

	def test_multiple_groups(self) -> None:
		"""Generate multiple repo names."""
		result = generate_repo_names("SEB", "26", 3)
		assert result == ["SEB-26-G01", "SEB-26-G02", "SEB-26-G03"]

	def test_single_group(self) -> None:
		"""Generate single repo name in a list."""
		result = generate_repo_names("SEB", "26", 1)
		assert result == ["SEB-26-G01"]

	def test_empty_list(self) -> None:
		"""Zero groups should return empty list."""
		result = generate_repo_names("SEB", "26", 0)
		assert result == []


class TestValidateRepoName:
	"""Tests for validate_repo_name function."""

	def test_valid_names(self) -> None:
		"""Valid repo names should pass validation."""
		assert validate_repo_name("SEB-26-G01") is True
		assert validate_repo_name("CS-25-G01") is True
		assert validate_repo_name("DATA-SCI-26-G99") is True
		assert validate_repo_name("math-25-g01") is True  # Lowercase also valid

	def test_invalid_names(self) -> None:
		"""Invalid repo names should fail validation."""
		# Missing parts
		assert validate_repo_name("SEB-26") is False
		assert validate_repo_name("SEB-G01") is False
		assert validate_repo_name("26-G01") is False
		
		# Wrong format
		assert validate_repo_name("SEB-26-G1") is False  # Single digit
		assert validate_repo_name("SEB-26-G001") is False  # Three digits
		assert validate_repo_name("SEB-26-X01") is False  # Wrong prefix
		assert validate_repo_name("SEB-2-G01") is False  # Single digit year
		assert validate_repo_name("SEB-2026-G01") is False  # Four digit year


class TestParseRepoName:
	"""Tests for parse_repo_name function."""

	def test_parse_valid_name(self) -> None:
		"""Parse a valid repo name into components."""
		result = parse_repo_name("SEB-26-G01")
		assert result == {
			"course_code": "SEB",
			"school_year": "26",
			"group_number": 1,
		}

	def test_parse_with_hyphenated_course(self) -> None:
		"""Parse name with hyphenated course code."""
		result = parse_repo_name("DATA-SCI-25-G05")
		assert result == {
			"course_code": "DATA-SCI",
			"school_year": "25",
			"group_number": 5,
		}

	def test_parse_invalid_name(self) -> None:
		"""Invalid names should return None."""
		assert parse_repo_name("invalid") is None
		assert parse_repo_name("SEB-26-G1") is None
		assert parse_repo_name("SEB-26") is None
