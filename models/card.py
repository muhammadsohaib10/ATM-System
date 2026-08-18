"""
Card class representing an ATM Debit/ATM Card.
Demonstrates encapsulation with private/protected attributes for card state and PIN security.
"""

from enum import Enum
import re
from exceptions.custom_exceptions import (
    CardBlockedError,
    InvalidPINError,
)


class CardStatus(Enum):
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"


class Card:
    """
    Represents an ATM Card issued to a Customer.
    Manages PIN verification, strike-tracking for failed attempts, and card status.
    """
    MAX_FAILED_ATTEMPTS = 3

    def __init__(self, card_number: str, customer_id: str, pin: str, status: CardStatus = CardStatus.ACTIVE):
        self._card_number: str = card_number
        self._customer_id: str = customer_id
        self._validate_pin_format(pin)
        self._pin: str = pin
        self._status: CardStatus = status
        self._failed_attempts: int = 0

    @staticmethod
    def _validate_pin_format(pin: str) -> None:
        """Validates that PIN is exactly 4 numeric digits."""
        if not isinstance(pin, str) or not re.fullmatch(r"\d{4}", pin):
            raise InvalidPINError("PIN must be exactly 4 numeric digits.")

    @property
    def card_number(self) -> str:
        """Read-only property for card number."""
        return self._card_number

    @property
    def customer_id(self) -> str:
        """Read-only property for customer ID."""
        return self._customer_id

    @property
    def status(self) -> CardStatus:
        """Read-only property for card status."""
        return self._status

    @property
    def is_blocked(self) -> bool:
        """Returns True if the card is blocked."""
        return self._status == CardStatus.BLOCKED

    @property
    def failed_attempts(self) -> int:
        """Returns the number of consecutive failed PIN attempts."""
        return self._failed_attempts

    def verify_pin(self, entered_pin: str) -> bool:
        """
        Verifies entered PIN against stored PIN.
        Increments failed attempt count on failure and blocks card on 3 failed attempts.
        """
        if self.is_blocked:
            raise CardBlockedError("Card is BLOCKED. Transactions are disabled.")

        if self._pin == entered_pin:
            self._failed_attempts = 0
            return True

        self._failed_attempts += 1
        remaining = self.MAX_FAILED_ATTEMPTS - self._failed_attempts
        if self._failed_attempts >= self.MAX_FAILED_ATTEMPTS:
            self._status = CardStatus.BLOCKED
            raise CardBlockedError(
                "Card is now BLOCKED due to 3 consecutive failed PIN attempts."
            )
        raise InvalidPINError(
            f"Incorrect PIN. {remaining} attempt(s) remaining before card is blocked."
        )

    def change_pin(self, old_pin: str, new_pin: str) -> None:
        """
        Changes the card's PIN if old PIN is valid and new PIN meets security criteria.
        """
        if self.is_blocked:
            raise CardBlockedError("Cannot change PIN: Card is BLOCKED.")

        if self._pin != old_pin:
            raise InvalidPINError("Old PIN verification failed.")

        self._validate_pin_format(new_pin)
        if old_pin == new_pin:
            raise InvalidPINError("New PIN cannot be the same as the old PIN.")

        self._pin = new_pin

    def block(self) -> None:
        """Explicitly blocks the card."""
        self._status = CardStatus.BLOCKED

    def unblock(self) -> None:
        """Unblocks the card and resets failed attempts."""
        self._status = CardStatus.ACTIVE
        self._failed_attempts = 0

    def __str__(self) -> str:
        masked_num = f"****-****-****-{self._card_number[-4:]}" if len(self._card_number) >= 4 else self._card_number
        return f"Card(Number: {masked_num}, Status: {self._status.value})"

    def __repr__(self) -> str:
        return f"Card(card_number='{self._card_number}', status={self._status})"
