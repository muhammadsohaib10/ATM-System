"""
Custom exception hierarchy for the ATM System.
Provides domain-specific exceptions to avoid generic exception handling.
"""


class ATMException(Exception):
    """Base exception for all ATM system errors."""
    def __init__(self, message: str = "An ATM error occurred."):
        self.message = message
        super().__init__(self.message)


class InvalidPINError(ATMException):
    """Raised when an entered PIN is incorrect or invalid format."""
    def __init__(self, message: str = "Invalid PIN entered."):
        super().__init__(message)


class CardBlockedError(ATMException):
    """Raised when an operation is attempted on a blocked card."""
    def __init__(self, message: str = "This card is blocked due to security reasons."):
        super().__init__(message)


class CardNotFoundError(ATMException):
    """Raised when a card cannot be found in the banking system."""
    def __init__(self, message: str = "Card not found in the system."):
        super().__init__(message)


class InsufficientBalanceError(ATMException):
    """Raised when an account has insufficient funds for a transaction."""
    def __init__(self, message: str = "Insufficient funds in the account."):
        super().__init__(message)


class MinimumBalanceViolationError(InsufficientBalanceError):
    """Raised when a withdrawal would breach the savings account minimum balance."""
    def __init__(self, message: str = "Transaction denied: Minimum required balance violated."):
        super().__init__(message)


class OverdraftLimitExceededError(InsufficientBalanceError):
    """Raised when a withdrawal would exceed the current account overdraft limit."""
    def __init__(self, message: str = "Transaction denied: Overdraft limit exceeded."):
        super().__init__(message)


class InsufficientATMFundsError(ATMException):
    """Raised when the ATM machine does not have enough total cash to dispense."""
    def __init__(self, message: str = "ATM does not have sufficient cash to fulfill this request."):
        super().__init__(message)


class NoteDispenseError(ATMException):
    """Raised when the ATM cannot dispense the requested amount with available note denominations."""
    def __init__(self, message: str = "ATM cannot dispense the exact amount with available denominations."):
        super().__init__(message)


class InvalidAmountError(ATMException):
    """Raised when an entered amount is negative, zero, or violates limit boundaries."""
    def __init__(self, message: str = "Invalid transaction amount."):
        super().__init__(message)


class AccountInactiveError(ATMException):
    """Raised when a transaction is attempted on an inactive or frozen account."""
    def __init__(self, message: str = "The account is inactive or blocked."):
        super().__init__(message)


class DailyLimitExceededError(ATMException):
    """Raised when a daily withdrawal or transfer limit is exceeded."""
    def __init__(self, message: str = "Daily transaction limit exceeded for this account."):
        super().__init__(message)


class InvalidAccountError(ATMException):
    """Raised when an account number does not exist or is invalid."""
    def __init__(self, message: str = "The specified account does not exist."):
        super().__init__(message)


class TransferSameAccountError(ATMException):
    """Raised when sender attempts to transfer funds to the exact same account."""
    def __init__(self, message: str = "Sender and receiver accounts cannot be the same."):
        super().__init__(message)
