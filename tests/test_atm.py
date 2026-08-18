"""
Unit tests for the Object-Oriented ATM System.
Verifies business logic, encapsulation, inheritance, polymorphism, abstraction,
custom exceptions, denomination calculations, atomicity, and daily limits.
"""

import sys
import os
import unittest
from datetime import datetime, date

# Add workspace directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from exceptions.custom_exceptions import (
    ATMException,
    AccountInactiveError,
    CardBlockedError,
    CardNotFoundError,
    DailyLimitExceededError,
    InsufficientATMFundsError,
    InsufficientBalanceError,
    InvalidAccountError,
    InvalidAmountError,
    InvalidPINError,
    MinimumBalanceViolationError,
    NoteDispenseError,
    OverdraftLimitExceededError,
    TransferSameAccountError,
)
from models.account import Account, AccountStatus, CurrentAccount, SavingsAccount
from models.atm import ATM
from models.bank import Bank
from models.card import Card, CardStatus
from models.customer import Customer
from models.transaction import (
    DepositTransaction,
    Transaction,
    TransactionType,
    TransferTransaction,
    WithdrawalTransaction,
)


class TestATMSystem(unittest.TestCase):
    """Comprehensive test suite for ATM System."""

    def setUp(self):
        """Set up fresh Bank, Customers, Accounts, Cards, and ATM for each test."""
        self.bank = Bank("Test National Bank")

        # Customer 1: Alice (owns a Savings and a Current account)
        self.cust1 = Customer("CUST-101", "Alice Smith", "+1-555-0101")
        self.card1 = Card("1111222233334444", "CUST-101", "1234")
        self.savings_acc = SavingsAccount("ACC-SAV-101", "Alice Smith", "CUST-101", initial_balance=50000.0, pin="1234")
        self.current_acc = CurrentAccount("ACC-CUR-101", "Alice Smith", "CUST-101", initial_balance=20000.0, pin="1234")

        self.bank.register_customer(self.cust1)
        self.bank.register_card(self.card1, "CUST-101")
        self.bank.register_account(self.savings_acc)
        self.bank.register_account(self.current_acc)

        # Customer 2: Bob (owns a Current account)
        self.cust2 = Customer("CUST-102", "Bob Johnson", "+1-555-0102")
        self.card2 = Card("5555666677778888", "CUST-102", "4321")
        self.bob_acc = CurrentAccount("ACC-CUR-102", "Bob Johnson", "CUST-102", initial_balance=10000.0, pin="4321")

        self.bank.register_customer(self.cust2)
        self.bank.register_card(self.card2, "CUST-102")
        self.bank.register_account(self.bob_acc)

        # ATM setup with known cash denominations:
        # 5000 x 10 (= 50,000) + 1000 x 20 (= 20,000) + 500 x 20 (= 10,000) = Rs. 80,000
        self.atm = ATM(
            "ATM-TEST-01",
            self.bank,
            initial_cash={5000: 10, 1000: 20, 500: 20},
        )

    # ---------------- 1. DEPOSIT TESTS ----------------

    def test_deposit_success(self):
        """Test successful cash deposit."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        initial_bal = self.savings_acc.balance
        initial_atm_cash = self.atm.get_total_cash()

        txn = self.atm.deposit(10000.0)

        self.assertEqual(self.savings_acc.balance, initial_bal + 10000.0)
        self.assertEqual(self.atm.get_total_cash(), initial_atm_cash + 10000.0)
        self.assertIsInstance(txn, DepositTransaction)
        self.assertEqual(txn.amount, 10000.0)
        self.assertEqual(len(self.savings_acc.transactions), 1)

    def test_deposit_invalid_amount(self):
        """Test deposit with zero and negative amounts raises InvalidAmountError."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")

        with self.assertRaises(InvalidAmountError):
            self.atm.deposit(0)

        with self.assertRaises(InvalidAmountError):
            self.atm.deposit(-500)

    # ---------------- 2. SAVINGS ACCOUNT RULES ----------------

    def test_savings_account_minimum_balance(self):
        """Savings account must not fall below Rs. 5,000 minimum balance."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")  # Balance is 50,000

        # Attempt to withdraw 46,000 (with 50 fee, balance would be 50,000 - 46,050 = 3,950 < 5,000)
        with self.assertRaises(MinimumBalanceViolationError):
            self.atm.withdraw(46000)

        # Successful withdrawal respecting minimum balance:
        # 50,000 - (40,000 + 50) = 9,950 >= 5,000
        txn, notes = self.atm.withdraw(40000)
        self.assertIsInstance(txn, WithdrawalTransaction)
        self.assertEqual(self.savings_acc.balance, 9950.0)

    def test_savings_account_max_withdrawal_per_txn(self):
        """Savings account enforces max Rs. 50,000 per transaction limit."""
        # Top up savings balance first
        self.savings_acc.deposit(100000.0)
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        with self.assertRaises(InvalidAmountError):
            self.atm.withdraw(55000)

    # ---------------- 3. CURRENT ACCOUNT OVERDRAFT RULES ----------------

    def test_current_account_overdraft_success(self):
        """Current account allows dipping into overdraft up to Rs. 50,000."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-CUR-101")  # Balance is 20,000

        # Withdraw 30,000 (balance becomes 20,000 - 30,050 = -10,050, within -50,000 overdraft limit)
        txn, notes = self.atm.withdraw(30000)
        self.assertEqual(self.current_acc.balance, -10050.0)
        self.assertEqual(sum(d * c for d, c in notes.items()), 30000)

    def test_current_account_overdraft_exceeded(self):
        """Current account rejects withdrawal exceeding -Rs. 50,000 overdraft limit."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-CUR-101")  # Balance is 20,000

        # Attempt to withdraw 75,000 (20,000 - 75,050 = -55,050 < -50,000)
        with self.assertRaises(OverdraftLimitExceededError):
            self.atm.withdraw(75000)

    # ---------------- 4. AUTHENTICATION & CARD BLOCKING ----------------

    def test_successful_card_authentication(self):
        """Test valid card insertion and PIN authentication."""
        card = self.atm.insert_card("1111222233334444")
        self.assertEqual(card.card_number, "1111222233334444")
        cust = self.atm.authenticate_pin("1234")
        self.assertEqual(cust.name, "Alice Smith")
        self.assertEqual(self.atm.current_account.account_number, "ACC-SAV-101")

    def test_card_blocking_after_3_failed_attempts(self):
        """Card must be blocked automatically after 3 consecutive wrong PIN attempts."""
        self.atm.insert_card("1111222233334444")

        # 1st attempt
        with self.assertRaises(InvalidPINError):
            self.atm.authenticate_pin("9999")
        self.assertEqual(self.card1.failed_attempts, 1)
        self.assertEqual(self.card1.status, CardStatus.ACTIVE)

        # 2nd attempt
        with self.assertRaises(InvalidPINError):
            self.atm.authenticate_pin("8888")
        self.assertEqual(self.card1.failed_attempts, 2)
        self.assertEqual(self.card1.status, CardStatus.ACTIVE)

        # 3rd attempt: must raise CardBlockedError and change status to BLOCKED
        with self.assertRaises(CardBlockedError):
            self.atm.authenticate_pin("7777")
        self.assertEqual(self.card1.failed_attempts, 3)
        self.assertTrue(self.card1.is_blocked)
        self.assertEqual(self.card1.status, CardStatus.BLOCKED)

        # 4th attempt: blocked card is immediately rejected
        with self.assertRaises(CardBlockedError):
            self.atm.authenticate_pin("1234")

    def test_card_not_found(self):
        """Inserting a non-existent card raises CardNotFoundError."""
        with self.assertRaises(CardNotFoundError):
            self.atm.insert_card("9999999999999999")

    # ---------------- 5. DAILY WITHDRAWAL LIMIT ----------------

    def test_daily_withdrawal_limit_enforcement(self):
        """Daily withdrawal limit of Rs. 100,000 must be enforced."""
        # Setup high balance current account
        self.current_acc.deposit(150000.0)
        self.atm.load_cash({5000: 20})  # Add cash to ATM

        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-CUR-101")

        # 1st withdrawal: 50,000
        self.atm.withdraw(50000)
        self.assertEqual(self.current_acc.daily_withdrawn_amount, 50000.0)

        # 2nd withdrawal: 50,000 (total = 100,000)
        self.atm.withdraw(50000)
        self.assertEqual(self.current_acc.daily_withdrawn_amount, 100000.0)

        # 3rd withdrawal: even 500 should be rejected as daily limit reached
        with self.assertRaises(DailyLimitExceededError):
            self.atm.withdraw(500)

    # ---------------- 6. ATM CASH & DENOMINATION DISPENSING ----------------

    def test_atm_denomination_calculation_and_inventory_deduction(self):
        """ATM calculates exact notes and deducts them from vault."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        # Initial inventory: {5000: 10, 1000: 20, 500: 20}
        # Request Rs. 7,500 -> 1x5000 + 2x1000 + 1x500 = 7,500
        txn, notes = self.atm.withdraw(7500)

        self.assertEqual(notes[5000], 1)
        self.assertEqual(notes[1000], 2)
        self.assertEqual(notes[500], 1)

        inv = self.atm.cash_inventory
        self.assertEqual(inv[5000], 9)
        self.assertEqual(inv[1000], 18)
        self.assertEqual(inv[500], 19)

    def test_insufficient_atm_funds_error(self):
        """ATM raises InsufficientATMFundsError when requested amount exceeds vault total."""
        # Empty ATM vault
        empty_atm = ATM("ATM-EMPTY", self.bank, initial_cash={5000: 0, 1000: 0, 500: 0})
        empty_atm.insert_card("1111222233334444")
        empty_atm.authenticate_pin("1234")

        with self.assertRaises(InsufficientATMFundsError):
            empty_atm.withdraw(5000)

    def test_note_dispense_error(self):
        """ATM raises NoteDispenseError when amount cannot be satisfied with available notes."""
        # ATM with only 5000 notes
        atm_only_5k = ATM("ATM-5K-ONLY", self.bank, initial_cash={5000: 10, 1000: 0, 500: 0})
        atm_only_5k.insert_card("1111222233334444")
        atm_only_5k.authenticate_pin("1234")

        # Cannot dispense Rs. 2,000 with only 5,000 notes
        with self.assertRaises(NoteDispenseError):
            atm_only_5k.withdraw(2000)

    # ---------------- 7. MONEY TRANSFER & ATOMICITY ----------------

    def test_successful_transfer_and_dual_transactions(self):
        """Transfer debits sender (with fee) and credits receiver atomically."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        alice_start_bal = self.savings_acc.balance  # 50,000
        bob_start_bal = self.bob_acc.balance        # 10,000

        sender_txn, receiver_txn = self.atm.transfer("ACC-CUR-102", 15000.0)

        # Alice: 50,000 - (15,000 + 100 fee) = 34,900
        self.assertEqual(self.savings_acc.balance, alice_start_bal - 15100.0)
        # Bob: 10,000 + 15,000 = 25,000
        self.assertEqual(self.bob_acc.balance, bob_start_bal + 15000.0)

        self.assertIsInstance(sender_txn, TransferTransaction)
        self.assertTrue(sender_txn.is_debit)
        self.assertEqual(sender_txn.fee, 100.0)

        self.assertIsInstance(receiver_txn, TransferTransaction)
        self.assertFalse(receiver_txn.is_debit)
        self.assertEqual(receiver_txn.fee, 0.0)

    def test_transfer_to_same_account_fails(self):
        """Transfer to the same account must raise TransferSameAccountError."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        with self.assertRaises(TransferSameAccountError):
            self.atm.transfer("ACC-SAV-101", 5000)

    def test_transfer_to_invalid_account_fails(self):
        """Transfer to non-existent account must raise InvalidAccountError."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")

        with self.assertRaises(InvalidAccountError):
            self.atm.transfer("ACC-NONEXISTENT", 5000)

    def test_transfer_insufficient_balance_atomicity(self):
        """Transfer with insufficient balance leaves both accounts unchanged."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-SAV-101")

        alice_start = self.savings_acc.balance
        bob_start = self.bob_acc.balance

        # Savings min balance is 5,000. Attempting to transfer 46,000 leaves < 5,000
        with self.assertRaises(MinimumBalanceViolationError):
            self.atm.transfer("ACC-CUR-102", 46000)

        self.assertEqual(self.savings_acc.balance, alice_start)
        self.assertEqual(self.bob_acc.balance, bob_start)

    # ---------------- 8. MINI STATEMENT ----------------

    def test_mini_statement_limit(self):
        """Mini statement returns at most the last 5 transactions in proper order."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")
        self.atm.select_account("ACC-CUR-101")

        # Perform 7 deposits
        for i in range(1, 8):
            self.atm.deposit(1000 * i)

        statement = self.atm.get_mini_statement(limit=5)
        self.assertEqual(len(statement), 5)
        # Verify the transactions are the last 5 (3000, 4000, 5000, 6000, 7000)
        self.assertEqual(statement[0].amount, 3000.0)
        self.assertEqual(statement[-1].amount, 7000.0)

    # ---------------- 9. POLYMORPHISM TESTS ----------------

    def test_polymorphic_withdrawal_limit_and_fees(self):
        """Demonstrates calculate_withdrawal_limit() polymorphism across Account subclasses."""
        # SavingsAccount with 50,000 balance:
        # Min balance = 5,000, fee = 50, max per txn = 50,000
        # Available = min(50000, 50000 - 5000 - 50, 100000) = 44,950
        sav_limit = self.savings_acc.calculate_withdrawal_limit()
        self.assertEqual(sav_limit, 44950.0)

        # CurrentAccount with 20,000 balance:
        # Overdraft = 50,000, fee = 50, max per txn = 100,000
        # Available = min(100000, 20000 + 50000 - 50, 100000) = 69,950
        cur_limit = self.current_acc.calculate_withdrawal_limit()
        self.assertEqual(cur_limit, 69950.0)

    # ---------------- 10. PIN CHANGE & SECURITY ----------------

    def test_pin_change_success_and_failures(self):
        """Test PIN change rules."""
        self.atm.insert_card("1111222233334444")
        self.atm.authenticate_pin("1234")

        # Wrong old PIN
        with self.assertRaises(InvalidPINError):
            self.atm.change_pin("0000", "5678")

        # Invalid format (non-numeric or not 4 digits)
        with self.assertRaises(InvalidPINError):
            self.atm.change_pin("1234", "12A4")
        with self.assertRaises(InvalidPINError):
            self.atm.change_pin("1234", "123")

        # Same PIN
        with self.assertRaises(InvalidPINError):
            self.atm.change_pin("1234", "1234")

        # Successful change
        self.atm.change_pin("1234", "5678")
        self.atm.eject_card()

        # Verify login with new PIN
        self.atm.insert_card("1111222233334444")
        cust = self.atm.authenticate_pin("5678")
        self.assertIsNotNone(cust)


if __name__ == "__main__":
    unittest.main()
