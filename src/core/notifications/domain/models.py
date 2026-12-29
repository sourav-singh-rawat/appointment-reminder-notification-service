from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NotificationMessage:
    recipient: str
    body: str
    recipient_name: str | None = None
    subject: str | None = None


@dataclass(frozen=True, slots=True)
class NotificationResult:
    success: bool
    detail: str | None = None
