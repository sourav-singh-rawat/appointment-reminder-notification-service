from typing import Protocol, runtime_checkable

from src.core.notifications.domain.models import NotificationMessage, NotificationResult


@runtime_checkable
class NotificationProvider(Protocol):
    def send(self, message: NotificationMessage) -> NotificationResult: ...
