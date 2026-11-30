
from src.validator import (
    validate_internship,
    prepare_internship_record
)


def test_reject_missing_title():
    internship = {
        "company": "Example Company",
        "source_url": "https://example.com/internship"
    }

    valid, errors = validate_internship(internship)

    assert valid is False
    assert "Missing or invalid field: title" in errors


def test_reject_invalid_url():
    internship = {
        "title": "Python Intern",
        "company": "Example Company",
        "source_url": "javascript:alert(1)"
    }

    valid, errors = validate_internship(internship)

    assert valid is False
    assert any("Source URL" in error for error in errors)


def test_reject_non_dictionary_record():
    valid, errors = validate_internship("invalid data")

    assert valid is False
    assert "Internship record must be a dictionary." in errors


def test_prepare_valid_record():
    internship = {
        "title": "Python Intern",
        "company": "Example Company",
        "source_url": "https://example.com/internship"
    }

    result = prepare_internship_record(internship)

    assert result["valid"] is True
    assert result["record"]["title"] == "Python Intern"
    assert result["record"]["fee_status"] == "Not stated on source"
