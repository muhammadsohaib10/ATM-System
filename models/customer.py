"""
Customer class representing a bank customer.
Demonstrates object composition (a Customer owns accounts and an ATM card).
"""

from typing import Dict, List, Optional
from exceptions.custom_exceptions import InvalidAccountError
from models.account import Account
from models.card import Card


class Customer:
    """
    Represents a bank customer.
    Manages customer profile, linked accounts, and assigned ATM card.
    """

    def __init__(
        self,
        customer_id: str,
        name: str,
        contact: str,
        card: Optional[Card] = None,
    ):
        self._customer_id: str = customer_id
        self._name: str = name
        self._contact: str = contact
        self._card: Optional[Card] = card
        self._accounts: Dict[str, Account] = {}

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def contact(self) -> str:
        return self._contact

    @property
    def card(self) -> Optional[Card]:
        return self._card

    @property
    def accounts(self) -> List[Account]:
        """Returns list of accounts owned by this customer."""
        return list(self._accounts.values())

    def assign_card(self, card: Card) -> None:
        """Assigns an ATM card to this customer."""
        self._card = card

    def add_account(self, account: Account) -> None:
        """Adds a bank account to the customer's portfolio."""
        self._accounts[account.account_number] = account

    def get_account(self, account_number: str) -> Account:
        """Retrieves an account by its account number."""
        if account_number not in self._accounts:
            raise InvalidAccountError(
                f"Account '{account_number}' not found under customer '{self._name}'."
            )
        return self._accounts[account_number]

    def has_multiple_accounts(self) -> bool:
        """Checks if the customer owns more than one account."""
        return len(self._accounts) > 1

    def __str__(self) -> str:
        account_list = ", ".join(f"{acc.get_account_type_name()}({acc.account_number})" for acc in self._accounts.values())
        return f"Customer(ID: {self._customer_id}, Name: {self._name}, Accounts: [{account_list}])"

    def __repr__(self) -> str:
        return f"Customer(customer_id='{self._customer_id}', name='{self._name}')"
