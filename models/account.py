"""
Account classes demonstrating Abstraction, Encapsulation, Inheritance, and Polymorphism.
Account is an Abstract Base Class (ABC) subclassed by SavingsAccount and CurrentAccount.
"""

from abc import ABC, abstractmethod
from datetime import date, datetime
from enum import Enum
import re
from typing import List, Tuple

from exceptions.custom_exceptions import (
    AccountInactiveError,
    DailyLimitExceededError,
    InsufficientBalanceError,
    InvalidAccountError,
    InvalidAmountError,
    InvalidPINError,
    MinimumBalanceViolationError,
    OverdraftLimitExceededError,
    TransferSameAccountError,
)
from models.transaction import (
    DepositTransaction,
    Transaction,
    TransferTransaction,
    WithdrawalTransaction,
)


class AccountStatus(Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    FROZEN = "FROZEN"


class Account(ABC):
    """
    Abstract Base Class for bank accounts.
    Encapsulates balance, PIN, status, daily limits, and transaction history.
    """

    MIN_WITHDRAWAL: float = 500.0
    MAX_DAILY_WITHDRAWAL: float = 100000.0
    DEFAULT_WITHDRAWAL_FEE: float = 50.0
    DEFAULT_TRANSFER_FEE: float = 100.0

    def __init__(
        self,
        account_number: str,
        account_holder_name: str,
        customer_id: str,
        initial_balance: float = 0.0,
        pin: str = "1234",
        status: AccountStatus = AccountStatus.ACTIVE,
    ):
        self._account_number: str = account_number
        self._account_holder_name: str = account_holder_name
        self._customer_id: str = customer_id
        self._balance: float = float(initial_balance)
        self._validate_pin_format(pin)
        self._pin: str = pin
        self._status: AccountStatus = status
        self._transactions: List[Transaction] = []
        self._daily_withdrawn_amount: float = 0.0
        self._daily_transferred_amount: float = 0.0
        self._last_transaction_date: date = datetime.now().date()

    @staticmethod
    def _validate_pin_format(pin: str) -> None:
        """Validates that PIN is exactly 4 numeric digits."""
        if not isinstance(pin, str) or not re.fullmatch(r"\d{4}", pin):
            raise InvalidPINError("PIN must be exactly 4 numeric digits.")

    # ---------------- ENCAPSULATION PROPERTIES ----------------

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def account_holder_name(self) -> str:
        return self._account_holder_name

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def balance(self) -> float:
        """Protected read-only access to balance. Mutated only via controlled operations."""
        return self._balance

    @property
    def status(self) -> AccountStatus:
        return self._status

    @property
    def is_active(self) -> bool:
        return self._status == AccountStatus.ACTIVE

    @property
    def daily_withdrawn_amount(self) -> float:
        self._check_and_reset_daily_limits()
        return self._daily_withdrawn_amount

    @property
    def daily_remaining_withdrawal_limit(self) -> float:
        self._check_and_reset_daily_limits()
        return max(0.0, self.MAX_DAILY_WITHDRAWAL - self._daily_withdrawn_amount)

    @property
    def transactions(self) -> List[Transaction]:
        """Returns a shallow copy of the transaction history to preserve encapsulation."""
        return list(self._transactions)

    # ---------------- DAILY LIMITS & STATUS MANAGEMENT ----------------

    def _check_and_reset_daily_limits(self) -> None:
        """Resets daily counters if the date has changed since last transaction."""
        today = datetime.now().date()
        if today != self._last_transaction_date:
            self._daily_withdrawn_amount = 0.0
            self._daily_transferred_amount = 0.0
            self._last_transaction_date = today

    def activate(self) -> None:
        self._status = AccountStatus.ACTIVE

    def deactivate(self) -> None:
        self._status = AccountStatus.INACTIVE

    def validate_pin(self, entered_pin: str) -> bool:
        """Validates PIN against the account PIN."""
        if not self.is_active:
            raise AccountInactiveError("Cannot authenticate: Account is inactive.")
        return self._pin == entered_pin

    def change_pin(self, old_pin: str, new_pin: str) -> None:
        """Changes the account PIN after verifying old PIN and new PIN format."""
        if not self.is_active:
            raise AccountInactiveError("Cannot change PIN: Account is inactive.")
        if self._pin != old_pin:
            raise InvalidPINError("Current PIN is incorrect.")
        self._validate_pin_format(new_pin)
        if old_pin == new_pin:
            raise InvalidPINError("New PIN cannot be the same as the current PIN.")
        self._pin = new_pin

    # ---------------- ABSTRACT METHODS (POLYMORPHISM) ----------------

    @abstractmethod
    def get_account_type_name(self) -> str:
        """Returns the human-readable account type name."""
        pass

    @abstractmethod
    def calculate_withdrawal_limit(self) -> float:
        """
        Polymorphic calculation of maximum allowed withdrawal amount right now.
        Considers account-specific rules (minimum balance / overdraft), daily limits, and per-txn limits.
        """
        pass

    @abstractmethod
    def check_available_balance(self, amount: float, fee: float = 0.0) -> None:
        """
        Polymorphic balance check.
        Raises domain exceptions if the proposed withdrawal/transfer violates balance constraints.
        """
        pass

    @abstractmethod
    def get_withdrawal_fee(self) -> float:
        """Polymorphic withdrawal fee calculation."""
        pass

    @abstractmethod
    def get_transfer_fee(self) -> float:
        """Polymorphic transfer fee calculation."""
        pass

    # ---------------- CORE BANKING TRANSACTIONS ----------------

    def deposit(self, amount: float) -> DepositTransaction:
        """
        Deposits funds into the account.
        Validates amount, updates balance, and logs transaction.
        """
        if not self.is_active:
            raise AccountInactiveError("Cannot deposit: Account is not active.")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise InvalidAmountError("Deposit amount must be a positive number.")

        self._balance += float(amount)
        txn = DepositTransaction(account_number=self._account_number, amount=float(amount))
        self._transactions.append(txn)
        return txn

    def withdraw(self, amount: float) -> WithdrawalTransaction:
        """
        Withdraws funds from the account.
        Validates constraints, deducts amount and fee, updates daily usage, and logs transaction.
        """
        if not self.is_active:
            raise AccountInactiveError("Cannot withdraw: Account is not active.")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be a positive number.")
        if amount < self.MIN_WITHDRAWAL:
            raise InvalidAmountError(f"Minimum withdrawal amount is Rs. {self.MIN_WITHDRAWAL:,.0f}.")

        self._check_and_reset_daily_limits()

        if self._daily_withdrawn_amount + amount > self.MAX_DAILY_WITHDRAWAL:
            remaining = max(0.0, self.MAX_DAILY_WITHDRAWAL - self._daily_withdrawn_amount)
            raise DailyLimitExceededError(
                f"Daily withdrawal limit of Rs. {self.MAX_DAILY_WITHDRAWAL:,.0f} exceeded. "
                f"Remaining limit today: Rs. {remaining:,.0f}."
            )

        fee = self.get_withdrawal_fee()
        self.check_available_balance(amount, fee)

        total_deduction = float(amount) + fee
        self._balance -= total_deduction
        self._daily_withdrawn_amount += float(amount)

        txn = WithdrawalTransaction(
            account_number=self._account_number,
            amount=float(amount),
            fee=fee,
        )
        self._transactions.append(txn)
        return txn

    def transfer(self, target_account: "Account", amount: float) -> Tuple[TransferTransaction, TransferTransaction]:
        """
        Transfers funds from this account to a target account.
        Ensures logical atomicity: either both sides succeed, or neither balance changes.
        """
        if not self.is_active:
            raise AccountInactiveError("Cannot transfer: Sender account is not active.")
        if target_account is None or not isinstance(target_account, Account):
            raise InvalidAccountError("Destination account is invalid or does not exist.")
        if not target_account.is_active:
            raise AccountInactiveError("Cannot transfer: Beneficiary account is not active.")
        if self._account_number == target_account.account_number:
            raise TransferSameAccountError("Sender and receiver accounts cannot be the same.")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise InvalidAmountError("Transfer amount must be a positive number.")

        self._check_and_reset_daily_limits()
        fee = self.get_transfer_fee()
        self.check_available_balance(amount, fee)

        # Atomic Execution:
        # Step 1: Debit sender
        total_debit = float(amount) + fee
        self._balance -= total_debit

        try:
            # Step 2: Credit receiver
            target_account._receive_transfer_credit(float(amount))
        except Exception as e:
            # Rollback sender debit in case of any receiver issue
            self._balance += total_debit
            raise e

        # Step 3: Record transaction objects for both accounts
        sender_txn = TransferTransaction(
            account_number=self._account_number,
            amount=float(amount),
            counterparty_account_number=target_account.account_number,
            is_debit=True,
            fee=fee,
        )
        receiver_txn = TransferTransaction(
            account_number=target_account.account_number,
            amount=float(amount),
            counterparty_account_number=self._account_number,
            is_debit=False,
            fee=0.0,
        )

        self._transactions.append(sender_txn)
        target_account._transactions.append(receiver_txn)

        self._daily_transferred_amount += float(amount)
        return sender_txn, receiver_txn

    def _receive_transfer_credit(self, amount: float) -> None:
        """Internal method called by transfer() to safely credit the destination account."""
        if not self.is_active:
            raise AccountInactiveError("Beneficiary account is not active.")
        self._balance += amount

    def get_mini_statement(self, limit: int = 5) -> List[Transaction]:
        """Returns the last N transactions (up to limit)."""
        return self._transactions[-limit:] if self._transactions else []

    def __str__(self) -> str:
        return f"{self.get_account_type_name()} [ACC: {self._account_number}] | Balance: Rs. {self._balance:,.2f} | Status: {self._status.value}"


class SavingsAccount(Account):
    """
    Savings Account implementation.
    Enforces minimum balance requirement (Rs. 5,000) and max withdrawal per transaction (Rs. 50,000).
    """

    MINIMUM_BALANCE: float = 5000.0
    MAX_WITHDRAWAL_PER_TXN: float = 50000.0

    def get_account_type_name(self) -> str:
        return "Savings Account"

    def get_withdrawal_fee(self) -> float:
        return self.DEFAULT_WITHDRAWAL_FEE

    def get_transfer_fee(self) -> float:
        return self.DEFAULT_TRANSFER_FEE

    def calculate_withdrawal_limit(self) -> float:
        """
        Polymorphic limit for Savings Account:
        Bounded by per-transaction cap, available balance above Rs. 5,000, and daily limit remaining.
        """
        fee = self.get_withdrawal_fee()
        available_above_min = max(0.0, self._balance - self.MINIMUM_BALANCE - fee)
        daily_rem = self.daily_remaining_withdrawal_limit
        return min(self.MAX_WITHDRAWAL_PER_TXN, available_above_min, daily_rem)

    def check_available_balance(self, amount: float, fee: float = 0.0) -> None:
        """
        Enforces:
        1. Max withdrawal per transaction = Rs. 50,000.
        2. Account balance cannot fall below Rs. 5,000 minimum balance.
        """
        if amount > self.MAX_WITHDRAWAL_PER_TXN:
            raise InvalidAmountError(
                f"Savings account allows maximum Rs. {self.MAX_WITHDRAWAL_PER_TXN:,.0f} per withdrawal transaction."
            )

        required_total = amount + fee
        if self._balance - required_total < self.MINIMUM_BALANCE:
            max_possible = max(0.0, self._balance - self.MINIMUM_BALANCE - fee)
            raise MinimumBalanceViolationError(
                f"Savings account must maintain a minimum balance of Rs. {self.MINIMUM_BALANCE:,.0f}. "
                f"Current Balance: Rs. {self._balance:,.2f}, Total needed (incl. Rs. {fee:,.0f} fee): Rs. {required_total:,.2f}. "
                f"Maximum available for withdrawal: Rs. {max_possible:,.2f}."
            )


class CurrentAccount(Account):
    """
    Current Account implementation.
    Supports overdraft facility up to Rs. 50,000 and business-tier transaction rules.
    """

    OVERDRAFT_LIMIT: float = 50000.0
    MAX_WITHDRAWAL_PER_TXN: float = 100000.0

    def get_account_type_name(self) -> str:
        return "Current Account"

    def get_withdrawal_fee(self) -> float:
        return self.DEFAULT_WITHDRAWAL_FEE

    def get_transfer_fee(self) -> float:
        return self.DEFAULT_TRANSFER_FEE

    @property
    def overdraft_limit(self) -> float:
        return self.OVERDRAFT_LIMIT

    def calculate_withdrawal_limit(self) -> float:
        """
        Polymorphic limit for Current Account:
        Includes overdraft facility up to -Rs. 50,000 and bounded by daily remaining limit.
        """
        fee = self.get_withdrawal_fee()
        available_with_overdraft = max(0.0, self._balance + self.OVERDRAFT_LIMIT - fee)
        daily_rem = self.daily_remaining_withdrawal_limit
        return min(self.MAX_WITHDRAWAL_PER_TXN, available_with_overdraft, daily_rem)

    def check_available_balance(self, amount: float, fee: float = 0.0) -> None:
        """
        Enforces overdraft limit:
        Balance after deduction must not fall below -Rs. 50,000.
        """
        required_total = amount + fee
        if self._balance - required_total < -self.OVERDRAFT_LIMIT:
            max_possible = max(0.0, self._balance + self.OVERDRAFT_LIMIT - fee)
            raise OverdraftLimitExceededError(
                f"Current account overdraft limit of Rs. {self.OVERDRAFT_LIMIT:,.0f} exceeded. "
                f"Current Balance: Rs. {self._balance:,.2f}, Required: Rs. {required_total:,.2f} (incl. fee). "
                f"Maximum available for withdrawal: Rs. {max_possible:,.2f}."
            )
