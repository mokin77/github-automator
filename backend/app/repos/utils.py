"""Utility functions for repo naming conventions and school year calculation."""

from datetime import date


def current_school_year() -> str:
	"""Calculate school year based on current date.
	
	Sep-Jul maps to starting year (Sep 2025-Jul 2026 = '25')
	Aug onwards = next year suffix
	
	From low-level-design.md lines 260-267.
	"""
	today = date.today()
	year = today.year
	start = year if today.month >= 8 else year - 1
	return str(start)[-2:]  # "25" for 2025


def generate_repo_name(course_code: str, school_year: str, group_number: int) -> str:
	"""Generate single repo name: COURSE-YY-GXX
	
	Args:
	    course_code: The course code (e.g., "SEB")
	    school_year: Two-digit school year (e.g., "26")
	    group_number: Group number (1-indexed, will be zero-padded to 2 digits)
	
	Returns:
	    Formatted repo name (e.g., "SEB-26-G01")
	"""
	return f"{course_code}-{school_year}-G{group_number:02d}"


def generate_repo_names(course_code: str, school_year: str, group_count: int) -> list[str]:
	"""Generate multiple repo names: COURSE-YY-G01, COURSE-YY-G02, ...
	
	Args:
	    course_code: The course code (e.g., "SEB")
	    school_year: Two-digit school year (e.g., "26")
	    group_count: Number of groups to generate
	
	Returns:
	    List of repo names (e.g., ["SEB-26-G01", "SEB-26-G02", ...])
	"""
	return [generate_repo_name(course_code, school_year, i) for i in range(1, group_count + 1)]


def validate_repo_name(name: str) -> bool:
	"""Validate that a repo name matches the expected pattern COURSE-YY-GXX.
	
	Pattern:
	- COURSE: One or more uppercase letters/numbers/hyphens
	- YY: Two digits
	- GXX: G followed by exactly 2 digits (01-99)
	
	Args:
	    name: The repo name to validate
	
	Returns:
	    True if valid, False otherwise
	"""
	import re
	# Pattern: COURSE-YY-GXX where XX is 01-99
	pattern = r'^[A-Za-z0-9-]+-\d{2}-G\d{2}$'
	return bool(re.match(pattern, name))


def parse_repo_name(name: str) -> dict[str, str | int] | None:
	"""Parse a repo name into its components.
	
	Args:
	    name: The repo name to parse (e.g., "SEB-26-G01")
	
	Returns:
	    Dict with keys: course_code, school_year, group_number
	    Or None if parsing fails
	"""
	import re
	match = re.match(r'^([A-Za-z0-9-]+)-(\d{2})-G(\d{2})$', name)
	if match:
		return {
			"course_code": match.group(1),
			"school_year": match.group(2),
			"group_number": int(match.group(3)),
		}
	return None
