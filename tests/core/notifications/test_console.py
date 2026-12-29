import pytest

from src.core.notifications import (
    ConsoleNotificationProvider,
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
)


def test_console_provider_implements_protocol() -> None:
    provider = ConsoleNotificationProvider()
    assert isinstance(provider, NotificationProvider)


def test_console_provider_send_with_recipient_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    provider = ConsoleNotificationProvider()
    message = NotificationMessage(
        recipient="maria@email.com",
        recipient_name="Maria Silva",
        body="Olá Maria! You have an appointment tomorrow at 14:00.",
    )

    result = provider.send(message)
    captured = capsys.readouterr()

    expected = (
        'Sending email to Maria Silva (maria@email.com): '
        '"Olá Maria! You have an appointment tomorrow at 14:00."'
    )
    assert result == NotificationResult(success=True, detail=expected)
    assert captured.out.strip() == expected


def test_console_provider_send_without_recipient_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    provider = ConsoleNotificationProvider()
    message = NotificationMessage(
        recipient="maria@email.com",
        body="You have an appointment tomorrow at 14:00.",
    )

    result = provider.send(message)
    captured = capsys.readouterr()

    expected = (
        'Sending email to maria@email.com: '
        '"You have an appointment tomorrow at 14:00."'
    )
    assert result == NotificationResult(success=True, detail=expected)
    assert captured.out.strip() == expected
