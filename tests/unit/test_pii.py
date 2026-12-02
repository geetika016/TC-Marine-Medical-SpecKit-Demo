"""Personal-information screen (T017, FR-010, constitution V)."""
import pytest

from marine.pii import screen


@pytest.mark.parametrize("text", [
    "Seafarer CDN 123456789 wants to sail",
    "SIN 046 454 286",
    "email me at jane.doe@example.com",
    "call 613-555-0199",
    "A seafarer named John Smith asked",
    "Mr. Tremblay was declared unfit",
    "Le navigant nommé Jean Tremblay",
    "Can Captain Morgan return to sea?",
    "date of birth 1980-04-12",
])
def test_detects_personal_information(text):
    assert screen(text), text


@pytest.mark.parametrize("text", [
    "What must a master have before returning to sea after medical leave?",
    "Does section 275(3) apply after 6 months?",
    "Quel est le délai de 30 jours prévu à l'article 278?",
    "Does the Canada Shipping Act, 2001 s. 16.1 allow a review?",
    "What does Ship Safety Bulletin 05/2022 say about the STCW expiry date?",
])
def test_allows_generic_questions(text):
    assert not screen(text), text
