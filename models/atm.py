"""
ATM class representing the Automated Teller Machine hardware and session controller.
Encapsulates ATM cash inventory, denomination management, hardware session state,
and delegates core banking operations to domain objects (Bank, Account, Card, Transaction).
"""

from typing import Dict, List, Optional, Tuple
from exceptions.custom_exceptions import (
    AccountInactiveError,
    ATMException,
    CardBlockedError,
    CardNotFoundError,
    InsufficientATMFundsError,
    InvalidAccountError,
    InvalidAmountError,
    InvalidPINError,
    NoteDispenseError,
)
from models.account import Account
from models.bank import Bank
from models.card import Card, CardStatus
from models.customer import Customer
from models.transaction import (
    DepositTransaction,
    Transaction,
    TransferTransaction,
    WithdrawalTransaction,
)


class ATM:
    """
    ATM Machine Controller.
    Manages physical cash inventory (5000, 1000, 500 notes), card insertion session,
    and coordinates with Bank and Account models.
    """

    SUPPORTED_DENOMINATIONS: List[int] = [5000, 1000, 500]

    def __init__(self, atm_id: str, bank: Bank, initial_cash: Optional[Dict[int, int]] = None):
        self._atm_id: str = atm_id
        self._bank: Bank = bank
        # Default cash inventory: Rs. 5000 x 10, Rs. 1000 x 20, Rs. 500 x 20 = Rs. 80,000
        self._cash_inventory: Dict[int, int] = (
            initial_cash.copy() if initial_cash is not None else {5000: 10, 1000: 20, 500: 20}
        )
        self._current_card: Optional[Card] = None
        self._current_customer: Optional[Customer] = None
        self._current_account: Optional[Account] = None

    # ---------------- ENCAPSULATION & PROPERTIES ----------------

    @property
    def atm_id(self) -> str:
        return self._atm_id

    @property
    def bank_name(self) -> str:
        return self._bank.name

    @property
    def current_customer(self) -> Optional[Customer]:
        return self._current_customer

    @property
    def current_account(self) -> Optional[Account]:
        return self._current_account

    @property
    def current_card(self) -> Optional[Card]:
        return self._current_card

    @property
    def cash_inventory(self) -> Dict[int, int]:
        """Returns a copy of cash inventory to maintain encapsulation."""
        return dict(self._cash_inventory)

    def get_total_cash(self) -> float:
        """Dynamically calculates total cash stored in ATM vault."""
        return sum(denom * count for denom, count in self._cash_inventory.items())

    def load_cash(self, denomination_counts: Dict[int, int]) -> None:
        """Loads additional currency notes into the ATM."""
        for denom, count in denomination_counts.items():
            if denom in self.SUPPORTED_DENOMINATIONS and count > 0:
                self._cash_inventory[denom] = self._cash_inventory.get(denom, 0) + count

    # ---------------- CASH DISPENSING ALGORITHM ----------------

    def calculate_note_dispense(self, amount: int) -> Optional[Dict[int, int]]:
        """
        Determines if and how the requested amount can be dispensed using available notes.
        Uses exact denomination backtracking/greedy matching across [5000, 1000, 500].
        Returns dictionary of {denomination: count} or None if impossible.
        """
        if amount % min(self.SUPPORTED_DENOMINATIONS) != 0:
            return None

        # Sorted descending: 5000, 1000, 500
        denoms = sorted(self.SUPPORTED_DENOMINATIONS, reverse=True)
        inventory_copy = dict(self._cash_inventory)

        dispense_plan: Dict[int, int] = {}
        remaining = amount

        for denom in denoms:
            available_notes = inventory_copy.get(denom, 0)
            if available_notes > 0 and remaining >= denom:
                needed = remaining // denom
                used = min(needed, available_notes)
                if used > 0:
                    dispense_plan[denom] = used
                    remaining -= used * denom

        if remaining == 0:
            return dispense_plan
        return None

    def _deduct_cash_inventory(self, notes_dispensed: Dict[int, int]) -> None:
        """Deducts dispensed notes from ATM inventory."""
        for denom, count in notes_dispensed.items():
            self._cash_inventory[denom] = self._cash_inventory.get(denom, 0) - count

    def _add_cash_inventory(self, amount: float) -> None:
        """
        Adds deposited cash into ATM inventory.
        Breaks down deposited amount into largest feasible denominations.
        """
        remaining = int(amount)
        for denom in sorted(self.SUPPORTED_DENOMINATIONS, reverse=True):
            if remaining >= denom:
                count = remaining // denom
                self._cash_inventory[denom] = self._cash_inventory.get(denom, 0) + count
                remaining %= denom

    # ---------------- AUTHENTICATION & SESSION MANAGEMENT ----------------

    def insert_card(self, card_number: str) -> Card:
        """
        Inserts card into ATM. Validates that the card exists and is not blocked.
        """
        card = self._bank.get_card(card_number)
        if card.is_blocked:
            raise CardBlockedError("This card is BLOCKED. Please contact customer support.")
        self._current_card = card
        return card

    def authenticate_pin(self, entered_pin: str) -> Customer:
        """
        Verifies PIN for the currently inserted card.
        On success, initializes customer and sets default account.
        """
        if not self._current_card:
            raise ATMException("No card inserted. Please insert your card first.")

        # verify_pin raises CardBlockedError or InvalidPINError
        self._current_card.verify_pin(entered_pin)

        customer = self._bank.get_customer_by_card(self._current_card.card_number)
        self._current_customer = customer

        # Set default active account
        if customer.accounts:
            self._current_account = customer.accounts[0]
        else:
            raise InvalidAccountError("No bank accounts linked to this customer.")

        return customer

    def select_account(self, account_number: str) -> Account:
        """Switches current operational account for multi-account customers."""
        if not self._current_customer:
            raise ATMException("Session not authenticated.")
        account = self._current_customer.get_account(account_number)
        self._current_account = account
        return account

    def eject_card(self) -> None:
        """Ends user session and clears hardware state."""
        self._current_card = None
        self._current_customer = None
        self._current_account = None

    # ---------------- CORE ATM USER OPERATIONS ----------------

    def _ensure_active_session(self) -> None:
        """Helper to ensure card is inserted, authenticated, and account selected."""
        if not self._current_card:
            raise ATMException("No card inserted.")
        if self._current_card.is_blocked:
            raise CardBlockedError("Card is blocked.")
        if not self._current_customer or not self._current_account:
            raise ATMException("Session not authenticated. Please log in.")
        if not self._current_account.is_active:
            raise AccountInactiveError("The selected account is inactive or frozen.")

    def check_balance(self) -> Tuple[float, float, str]:
        """
        Returns (current_balance, dynamic_withdrawal_limit, account_type_name).
        Demonstrates polymorphism via calculate_withdrawal_limit().
        """
        self._ensure_active_session()
        assert self._current_account is not None
        balance = self._current_account.balance
        limit = self._current_account.calculate_withdrawal_limit()
        return balance, limit, self._current_account.get_account_type_name()

    def deposit(self, amount: float) -> DepositTransaction:
        """
        Performs deposit into the currently selected account.
        Increases account balance and ATM cash reserve.
        """
        self._ensure_active_session()
        assert self._current_account is not None

        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be greater than zero.")

        txn = self._current_account.deposit(amount)
        self._add_cash_inventory(amount)
        return txn

    def withdraw(self, amount: float) -> Tuple[WithdrawalTransaction, Dict[int, int]]:
        """
        Executes withdrawal transaction:
        1. Checks session validity.
        2. Validates amount boundaries.
        3. Checks ATM total funds and denomination compatibility.
        4. Validates account balance and limits (polymorphically).
        5. Dispenses notes and executes deduction.
        """
        self._ensure_active_session()
        assert self._current_account is not None

        int_amount = int(amount)
        if int_amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be a positive number.")
        if int_amount < Account.MIN_WITHDRAWAL:
            raise InvalidAmountError(f"Minimum withdrawal amount is Rs. {Account.MIN_WITHDRAWAL:,.0f}.")
        if int_amount % 500 != 0:
            raise InvalidAmountError("Withdrawal amount must be a multiple of Rs. 500 (e.g. 500, 1000, 1500, 5000).")

        total_atm_cash = self.get_total_cash()
        if int_amount > total_atm_cash:
            raise InsufficientATMFundsError(
                f"ATM vault does not have sufficient cash. Available: Rs. {total_atm_cash:,.2f}."
            )

        notes_dispensed = self.calculate_note_dispense(int_amount)
        if not notes_dispensed:
            raise NoteDispenseError(
                "ATM cannot dispense this exact amount with currently available note denominations (Rs. 5000, 1000, 500)."
            )

        # Account withdrawal handles balance, per-transaction cap, min balance/overdraft, daily limits
        txn = self._current_account.withdraw(float(int_amount))
        self._deduct_cash_inventory(notes_dispensed)

        return txn, notes_dispensed

    def transfer(self, target_account_number: str, amount: float) -> Tuple[TransferTransaction, TransferTransaction]:
        """
        Executes an atomic transfer from the current account to the target account.
        """
        self._ensure_active_session()
        assert self._current_account is not None

        target_account = self._bank.get_account(target_account_number)
        sender_txn, receiver_txn = self._current_account.transfer(target_account, amount)
        return sender_txn, receiver_txn

    def change_pin(self, old_pin: str, new_pin: str) -> None:
        """
        Changes PIN for the inserted card and synchronizes with current account PIN.
        """
        self._ensure_active_session()
        assert self._current_card is not None
        assert self._current_account is not None

        self._current_card.change_pin(old_pin, new_pin)
        self._current_account.change_pin(old_pin, new_pin)

    def get_mini_statement(self, limit: int = 5) -> List[Transaction]:
        """
        Retrieves recent transactions for the selected account.
        """
        self._ensure_active_session()
        assert self._current_account is not None
        return self._current_account.get_mini_statement(limit)
