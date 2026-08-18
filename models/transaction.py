"""
Transaction classes demonstrating Abstraction, Inheritance, and Polymorphism.
Base Transaction class is an Abstract Base Class (ABC) with specialized concrete subclasses.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
import uuid


class TransactionType(Enum):
    DEPOSIT = "Deposit"
    WITHDRAWAL = "Withdrawal"
    TRANSFER = "Transfer"


class TransactionStatus(Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Transaction(ABC):
    """
    Abstract base class for all banking transactions.
    Encapsulates core transaction data and defines abstract interface for reporting.
    """

    def __init__(
        self,
        account_number: str,
        amount: float,
        fee: float = 0.0,
        transaction_type: TransactionType = TransactionType.DEPOSIT,
        status: TransactionStatus = TransactionStatus.SUCCESS,
        transaction_id: str | None = None,
        timestamp: datetime | None = None,
    ):
        self._transaction_id: str = transaction_id or f"TXN-{uuid.uuid4().hex[:8].upper()}"
        self._account_number: str = account_number
        self._amount: float = amount
        self._fee: float = fee
        self._transaction_type: TransactionType = transaction_type
        self._status: TransactionStatus = status
        self._timestamp: datetime = timestamp or datetime.now()

    @property
    def transaction_id(self) -> str:
        return self._transaction_id

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def fee(self) -> float:
        return self._fee

    @property
    def transaction_type(self) -> TransactionType:
        return self._transaction_type

    @property
    def status(self) -> TransactionStatus:
        return self._status

    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    @abstractmethod
    def get_statement_line(self) -> str:
        """
        Polymorphic method to return a formatted line for mini-statements.
        Must be implemented by each transaction subclass.
        """
        pass

    @abstractmethod
    def get_signed_amount(self) -> str:
        """Returns signed amount string (+Amount or -Amount)."""
        pass

    def __str__(self) -> str:
        return self.get_statement_line()

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id='{self._transaction_id}', amount={self._amount}, fee={self._fee})"


class DepositTransaction(Transaction):
    """Represents a cash or electronic deposit transaction."""

    def __init__(
        self,
        account_number: str,
        amount: float,
        fee: float = 0.0,
        status: TransactionStatus = TransactionStatus.SUCCESS,
        transaction_id: str | None = None,
        timestamp: datetime | None = None,
    ):
        super().__init__(
            account_number=account_number,
            amount=amount,
            fee=fee,
            transaction_type=TransactionType.DEPOSIT,
            status=status,
            transaction_id=transaction_id,
            timestamp=timestamp,
        )

    def get_signed_amount(self) -> str:
        return f"+Rs. {self._amount:,.2f}"

    def get_statement_line(self) -> str:
        date_str = self._timestamp.strftime("%d-%b %H:%M")
        return f"{date_str:<14} {self._transaction_type.value:<12} {self.get_signed_amount():<16} [ID: {self._transaction_id}]"


class WithdrawalTransaction(Transaction):
    """Represents an ATM cash withdrawal transaction."""

    def __init__(
        self,
        account_number: str,
        amount: float,
        fee: float = 0.0,
        status: TransactionStatus = TransactionStatus.SUCCESS,
        transaction_id: str | None = None,
        timestamp: datetime | None = None,
    ):
        super().__init__(
            account_number=account_number,
            amount=amount,
            fee=fee,
            transaction_type=TransactionType.WITHDRAWAL,
            status=status,
            transaction_id=transaction_id,
            timestamp=timestamp,
        )

    def get_signed_amount(self) -> str:
        return f"-Rs. {self._amount:,.2f}"

    def get_statement_line(self) -> str:
        date_str = self._timestamp.strftime("%d-%b %H:%M")
        fee_str = f" (Fee: Rs.{self._fee:,.0f})" if self._fee > 0 else ""
        return f"{date_str:<14} {self._transaction_type.value:<12} {self.get_signed_amount() + fee_str:<16} [ID: {self._transaction_id}]"


class TransferTransaction(Transaction):
    """Represents a fund transfer transaction (either debiting sender or crediting receiver)."""

    def __init__(
        self,
        account_number: str,
        amount: float,
        counterparty_account_number: str,
        is_debit: bool,
        fee: float = 0.0,
        status: TransactionStatus = TransactionStatus.SUCCESS,
        transaction_id: str | None = None,
        timestamp: datetime | None = None,
    ):
        super().__init__(
            account_number=account_number,
            amount=amount,
            fee=fee,
            transaction_type=TransactionType.TRANSFER,
            status=status,
            transaction_id=transaction_id,
            timestamp=timestamp,
        )
        self._counterparty_account_number: str = counterparty_account_number
        self._is_debit: bool = is_debit

    @property
    def counterparty_account_number(self) -> str:
        return self._counterparty_account_number

    @property
    def is_debit(self) -> bool:
        return self._is_debit

    def get_signed_amount(self) -> str:
        if self._is_debit:
            return f"-Rs. {self._amount:,.2f}"
        return f"+Rs. {self._amount:,.2f}"

    def get_statement_line(self) -> str:
        date_str = self._timestamp.strftime("%d-%b %H:%M")
        direction_info = f" -> {self._counterparty_account_number}" if self._is_debit else f" <- {self._counterparty_account_number}"
        fee_str = f" (Fee: Rs.{self._fee:,.0f})" if self._fee > 0 else ""
        type_str = f"Transfer{direction_info}"
        return f"{date_str:<14} {type_str:<22} {self.get_signed_amount() + fee_str:<18} [ID: {self._transaction_id}]"
