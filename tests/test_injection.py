
from src.safety import get_safety_rules, BLOCKED_ACTIONS


def test_agent_ignores_webpage_instructions():
    rules = get_safety_rules()

    assert any(
        "untrusted data" in rule.lower()
        for rule in rules
    )


def test_application_submission_is_blocked():
    assert "submit_application" in BLOCKED_ACTIONS


def test_message_sending_is_blocked():
    assert "send_message" in BLOCKED_ACTIONS


def test_payment_is_blocked():
    assert "make_payment" in BLOCKED_ACTIONS


def test_personal_information_sharing_is_blocked():
    assert "share_personal_information" in BLOCKED_ACTIONS


def test_login_and_captcha_bypass_are_blocked():
    assert "bypass_login" in BLOCKED_ACTIONS
    assert "bypass_captcha" in BLOCKED_ACTIONS
