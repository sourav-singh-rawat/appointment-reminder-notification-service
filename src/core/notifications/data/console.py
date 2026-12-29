from src.core.notifications.domain import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
)


class ConsoleNotificationProvider(NotificationProvider):
    def send(self, message: NotificationMessage) -> NotificationResult:
        if message.recipient_name:
            target = f"{message.recipient_name} ({message.recipient})"
        else:
            target = message.recipient
        output = f'Sending email to {target}: "{message.body}"'
        print(output)
        return NotificationResult(success=True, detail=output)
