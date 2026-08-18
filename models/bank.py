"""
Bank class managing customers, accounts, and cards.
Encapsulates central banking database logic without global variables.
"""

from typing import Dict, List, Optional, Tuple
from exceptions.custom_exceptions import (
    CardNotFoundError,
    InvalidAccountError,
)
from models.account import Account
from models.card import Card
from models.customer import Customer


class Bank:
    """
    Central Bank entity managing customers, accounts, and ATM cards.
    Provides registry, lookup, and validation methods.
    """

    def __init__(self, name: str = "National Trust Bank"):
        self._name: str = name
        self._customers: Dict[str, Customer] = {}
        self._accounts: Dict[str, Account] = {}
        self._cards: Dict[str, Card] = {}
        self._card_to_customer: Dict[str, str] = {}

    @property
    def name(self) -> str:
        return self._name

    def register_customer(self, customer: Customer) -> None:
        """Registers a customer in the bank repository."""
        self._customers[customer.customer_id] = customer

    def register_account(self, account: Account) -> None:
        """Registers an account and links it to its owner customer."""
        self._accounts[account.account_number] = account
        if account.customer_id in self._customers:
            self._customers[account.customer_id].add_account(account)

    def register_card(self, card: Card, customer_id: str) -> None:
        """Registers an ATM card and links it to a customer."""
        self._cards[card.card_number] = card
        self._card_to_customer[card.card_number] = customer_id
        if customer_id in self._customers:
            self._customers[customer_id].assign_card(card)

    def get_customer(self, customer_id: str) -> Customer:
        """Finds a customer by ID."""
        if customer_id not in self._customers:
            raise InvalidAccountError(f"Customer ID '{customer_id}' not found in {self._name}.")
        return self._customers[customer_id]

    def get_account(self, account_number: str) -> Account:
        """Finds an account by account number."""
        if account_number not in self._accounts:
            raise InvalidAccountError(f"Account number '{account_number}' not found.")
        return self._accounts[account_number]

    def get_card(self, card_number: str) -> Card:
        """Finds an ATM card by card number."""
        if card_number not in self._cards:
            raise CardNotFoundError(f"Card '{card_number}' not recognized by {self._name}.")
        return self._cards[card_number]

    def get_customer_by_card(self, card_number: str) -> Customer:
        """Retrieves the customer associated with a card number."""
        if card_number not in self._card_to_customer:
            raise CardNotFoundError(f"No customer linked to card number '{card_number}'.")
        cust_id = self._card_to_customer[card_number]
        return self.get_customer(cust_id)

    def authenticate_card(self, card_number: str, pin: str) -> Tuple[Customer, Card]:
        """
        Validates card existence and verifies entered PIN.
        Returns the associated Customer and Card instances.
        """
        card = self.get_card(card_number)
        card.verify_pin(pin)  # Will raise CardBlockedError or InvalidPINError appropriately
        customer = self.get_customer_by_card(card_number)
        return customer, card

    def get_all_accounts(self) -> List[Account]:
        """Returns all accounts registered in the bank."""
        return list(self._accounts.values())

    def get_all_customers(self) -> List[Customer]:
        """Returns all customers registered in the bank."""
        return list(self._customers.values())
