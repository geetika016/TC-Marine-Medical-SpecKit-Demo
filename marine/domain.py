"""Domain enums and value objects (T007; see specs/.../data-model.md)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum


class StrEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class Outcome(StrEnum):
    GROUNDED_ANSWER = "grounded_answer"
    CLARIFICATION = "clarification"
    REFERRAL = "referral"
    NO_ANSWER = "no_answer"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    RETIRED = "retired"


class LegalStatus(StrEnum):
    IN_FORCE = "in_force"
    PROPOSED = "proposed"
    NOT_IN_FORCE = "not_in_force"
    SUPERSEDED = "superseded"


class RefreshResult(StrEnum):
    UNCHANGED = "unchanged"
    CHANGED_PENDING = "changed_pending"
    FAILED = "failed"


class FeedbackKind(StrEnum):
    INCORRECT = "incorrect"
    OUTDATED = "outdated"
    UNSUPPORTED = "unsupported"


class Role(StrEnum):
    STAFF = "staff"
    CONTENT_OWNER = "content_owner"
    REVIEWER = "reviewer"


class AuthorityLevel(StrEnum):
    ACT = "act"
    REGULATION = "regulation"
    TC_GUIDANCE = "tc_guidance"
    INTERNATIONAL_REFERENCE = "international_reference"


# Lower rank = more authoritative; used to cite the controlling provision first (T047).
AUTHORITY_RANK = {
    AuthorityLevel.ACT: 0,
    AuthorityLevel.REGULATION: 1,
    AuthorityLevel.TC_GUIDANCE: 2,
    AuthorityLevel.INTERNATIONAL_REFERENCE: 3,
}

CONTEXT_VALUES = {
    "flag": ("canadian", "foreign", "unknown"),
    "role": ("master", "other_crew", "marine_pilot", "unknown"),
    "voyage": ("domestic", "international_stcw", "unknown"),
    "document": (
        "clinician_note", "medical_exam_report", "provisional_certificate",
        "ministerial_certificate", "decision_notice", "unknown",
    ),
}


@dataclass(frozen=True)
class ScenarioContext:
    """Non-identifying scenario context. Never persisted as identity."""

    flag: str = "unknown"
    role: str = "unknown"
    voyage: str = "unknown"
    document: str = "unknown"

    @classmethod
    def from_dict(cls, data: dict | None) -> "ScenarioContext":
        data = data or {}
        values = {}
        for key, allowed in CONTEXT_VALUES.items():
            value = data.get(key) or "unknown"
            if value not in allowed:
                raise ValueError(f"context.{key} must be one of {allowed}")
            values[key] = value
        return cls(**values)

    def to_dict(self) -> dict:
        return asdict(self)
