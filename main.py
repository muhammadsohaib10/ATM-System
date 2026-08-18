"""
Main entry point for the Object-Oriented Console-Based ATM System.
Coordinates demo data setup and interactive terminal user interface.
Handles input validation and delegates all business operations to domain classes.
"""

import sys
from typing import Dict, Optional

from exceptions.custom_exceptions import (
    AccountInactiveError,
    ATMException,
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
from models.account import Account, CurrentAccount, SavingsAccount
from models.atm import ATM
from models.bank import Bank
from models.card import Card
from models.customer import Customer


def create_demo_environment() -> ATM:
    """
    Initializes the Bank with sample customers, accounts, cards, and ATM hardware vault.
    Returns the configured ATM instance.
    """
    bank = Bank("Apex National Bank")

    # 1. Customer 1: Alice Smith (Holds both Savings and Current Accounts)
    cust1 = Customer("CUST-101", "Alice Smith", "+1-555-0199")
    card1 = Card("1111222233334444", "CUST-101", "1234")
    alice_savings = SavingsAccount(
        account_number="SAV-1001",
        account_holder_name="Alice Smith",
        customer_id="CUST-101",
        initial_balance=75000.0,
        pin="1234",
    )
    alice_current = CurrentAccount(
        account_number="CUR-1002",
        account_holder_name="Alice Smith",
        customer_id="CUST-101",
        initial_balance=25000.0,
        pin="1234",
    )

    bank.register_customer(cust1)
    bank.register_card(card1, "CUST-101")
    bank.register_account(alice_savings)
    bank.register_account(alice_current)

    # 2. Customer 2: Bob Johnson (Holds a Current Account)
    cust2 = Customer("CUST-102", "Bob Johnson", "+1-555-0288")
    card2 = Card("5555666677778888", "CUST-102", "4321")
    bob_current = CurrentAccount(
        account_number="CUR-2001",
        account_holder_name="Bob Johnson",
        customer_id="CUST-102",
        initial_balance=40000.0,
        pin="4321",
    )

    bank.register_customer(cust2)
    bank.register_card(card2, "CUST-102")
    bank.register_account(bob_current)

    # 3. ATM Setup with loaded cash denominations
    # Rs. 5000 x 10 (= 50,000) + Rs. 1000 x 25 (= 25,000) + Rs. 500 x 30 (= 15,000) = Rs. 90,000
    atm_vault: Dict[int, int] = {5000: 10, 1000: 25, 500: 30}
    atm = ATM(atm_id="ATM-CBD-001", bank=bank, initial_cash=atm_vault)

    return atm


def print_banner() -> None:
    print("=" * 60)
    print("       WELCOME TO APEX NATIONAL BANK ATM SYSTEM       ")
    print("=" * 60)


def print_demo_credentials() -> None:
    print("\n" + "-" * 60)
    print(" [DEMO CREDENTIALS FOR TESTING]")
    print(" Card 1: 1111222233334444 | PIN: 1234 | Alice Smith")
    print("         Accounts: SAV-1001 (Savings), CUR-1002 (Current)")
    print(" Card 2: 5555666677778888 | PIN: 4321 | Bob Johnson")
    print("         Accounts: CUR-2001 (Current)")
    print("-" * 60 + "\n")


def prompt_account_selection(atm: ATM) -> None:
    """Prompts customer to choose an account if they have multiple accounts."""
    customer = atm.current_customer
    if not customer:
        return

    accounts = customer.accounts
    if len(accounts) == 1:
        atm.select_account(accounts[0].account_number)
        return

    print("\n--- SELECT AN ACCOUNT ---")
    for idx, acc in enumerate(accounts, start=1):
        print(f"{idx}. {acc.get_account_type_name()} - ACC: {acc.account_number} (Balance: Rs. {acc.balance:,.2f})")

    while True:
        choice = input(f"Select account (1-{len(accounts)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(accounts):
            selected_acc = accounts[int(choice) - 1]
            atm.select_account(selected_acc.account_number)
            print(f"Selected: {selected_acc.get_account_type_name()} ({selected_acc.account_number})")
            break
        print(f"Invalid selection. Please enter a number between 1 and {len(accounts)}.")


def handle_check_balance(atm: ATM) -> None:
    balance, limit, acc_type = atm.check_balance()
    active_acc = atm.current_account
    assert active_acc is not None

    print("\n" + "=" * 45)
    print("               ACCOUNT BALANCE               ")
    print("=" * 45)
    print(f" Account Number   : {active_acc.account_number}")
    print(f" Account Holder   : {active_acc.account_holder_name}")
    print(f" Account Type     : {acc_type}")
    print(f" Current Balance  : Rs. {balance:,.2f}")
    print(f" Available Limit  : Rs. {limit:,.2f}")
    print(f" Daily Withdrawn  : Rs. {active_acc.daily_withdrawn_amount:,.2f} / Rs. {active_acc.MAX_DAILY_WITHDRAWAL:,.2f}")
    if isinstance(active_acc, CurrentAccount):
        print(f" Overdraft Limit  : Rs. {active_acc.overdraft_limit:,.2f}")
    print("=" * 45)


def handle_deposit(atm: ATM) -> None:
    print("\n--- CASH DEPOSIT ---")
    amount_str = input("Enter deposit amount in Rs.: ").strip()
    try:
        amount = float(amount_str)
        if amount <= 0:
            print("Error: Deposit amount must be positive.")
            return
        txn = atm.deposit(amount)
        print("\n Deposit Successful!")
        print(f" Transaction ID : {txn.transaction_id}")
        print(f" Amount Deposited: Rs. {txn.amount:,.2f}")
        print(f" New Balance     : Rs. {atm.current_account.balance:,.2f}")
    except ValueError:
        print("Error: Please enter a valid numerical amount.")
    except ATMException as e:
        print(f"Error: {e}")


def handle_withdraw(atm: ATM) -> None:
    print("\n--- CASH WITHDRAWAL ---")
    print(" Note: Denominations available: Rs. 5,000 | Rs. 1,000 | Rs. 500")
    print(" Transaction fee: Rs. 50.00 | Min: Rs. 500 | Max/txn: Rs. 50,000")
    amount_str = input("Enter amount to withdraw in Rs.: ").strip()
    try:
        amount = float(amount_str)
        txn, notes = atm.withdraw(amount)

        print("\n Cash Dispensed Successfully!")
        print(f" Transaction ID : {txn.transaction_id}")
        print(f" Amount         : Rs. {txn.amount:,.2f}")
        print(f" Fee Deducted   : Rs. {txn.fee:,.2f}")
        print(" Dispensed Notes:")
        for denom, count in sorted(notes.items(), reverse=True):
            if count > 0:
                print(f"   - Rs. {denom:,} x {count} note(s) = Rs. {denom * count:,.2f}")
        print(f" Remaining Balance: Rs. {atm.current_account.balance:,.2f}")
    except ValueError:
        print("Error: Please enter a valid numerical amount.")
    except (
        MinimumBalanceViolationError,
        OverdraftLimitExceededError,
        InsufficientBalanceError,
        InsufficientATMFundsError,
        NoteDispenseError,
        DailyLimitExceededError,
        InvalidAmountError,
        AccountInactiveError,
    ) as e:
        print(f"\n[WITHDRAWAL FAILED]: {e}")
    except ATMException as e:
        print(f"\n[ERROR]: {e}")


def handle_transfer(atm: ATM) -> None:
    print("\n--- MONEY TRANSFER ---")
    print(" Transaction fee: Rs. 100.00")
    target_acc_num = input("Enter Beneficiary Account Number: ").strip()
    if not target_acc_num:
        print("Error: Beneficiary account number cannot be empty.")
        return

    amount_str = input("Enter transfer amount in Rs.: ").strip()
    try:
        amount = float(amount_str)
        sender_txn, receiver_txn = atm.transfer(target_acc_num, amount)

        print("\n Funds Transferred Successfully!")
        print(f" Transaction ID : {sender_txn.transaction_id}")
        print(f" Transferred To : {target_acc_num}")
        print(f" Amount         : Rs. {sender_txn.amount:,.2f}")
        print(f" Fee Deducted   : Rs. {sender_txn.fee:,.2f}")
        print(f" Updated Balance: Rs. {atm.current_account.balance:,.2f}")
    except ValueError:
        print("Error: Please enter a valid numerical amount.")
    except (
        TransferSameAccountError,
        InvalidAccountError,
        MinimumBalanceViolationError,
        OverdraftLimitExceededError,
        InsufficientBalanceError,
        AccountInactiveError,
        InvalidAmountError,
    ) as e:
        print(f"\n[TRANSFER FAILED]: {e}")
    except ATMException as e:
        print(f"\n[ERROR]: {e}")


def handle_change_pin(atm: ATM) -> None:
    print("\n--- CHANGE PIN ---")
    old_pin = input("Enter current 4-digit PIN: ").strip()
    new_pin = input("Enter new 4-digit PIN: ").strip()
    confirm_pin = input("Confirm new 4-digit PIN: ").strip()

    if new_pin != confirm_pin:
        print("Error: New PIN and Confirmation PIN do not match.")
        return

    try:
        atm.change_pin(old_pin, new_pin)
        print("\n PIN Changed Successfully! Please remember your new PIN.")
    except (InvalidPINError, CardBlockedError) as e:
        print(f"\n[PIN CHANGE FAILED]: {e}")
    except ATMException as e:
        print(f"\n[ERROR]: {e}")


def handle_mini_statement(atm: ATM) -> None:
    active_acc = atm.current_account
    assert active_acc is not None

    statement = atm.get_mini_statement(limit=5)

    print("\n" + "=" * 65)
    print(f"                   MINI STATEMENT                   ")
    print("=" * 65)
    print(f" Account: {active_acc.account_number} ({active_acc.get_account_type_name()})")
    print(f" Holder : {active_acc.account_holder_name}")
    print("-" * 65)
    print(f" {'Date/Time':<14} {'Type':<22} {'Amount':<18} {'Details'}")
    print("-" * 65)

    if not statement:
        print(" No recent transactions found.")
    else:
        for txn in reversed(statement):
            print(f" {txn.get_statement_line()}")

    print("-" * 65)
    print(f" Current Balance: Rs. {active_acc.balance:,.2f}")
    print("=" * 65)


def run_atm_session(atm: ATM) -> None:
    """Executes the logged-in ATM menu loop."""
    prompt_account_selection(atm)

    while True:
        active_acc = atm.current_account
        acc_info = (
            f"[{active_acc.get_account_type_name()}: {active_acc.account_number}]"
            if active_acc
            else ""
        )

        print("\n" + "=" * 32)
        print(f"          ATM MENU {acc_info}")
        print("=" * 32)
        print(" 1. Check Balance")
        print(" 2. Deposit")
        print(" 3. Withdraw")
        print(" 4. Transfer Money")
        print(" 5. Change PIN")
        print(" 6. Mini Statement")
        if atm.current_customer and atm.current_customer.has_multiple_accounts():
            print(" 7. Switch Account")
            print(" 8. Exit / Eject Card")
            exit_opt = "8"
        else:
            print(" 7. Exit / Eject Card")
            exit_opt = "7"
        print("=" * 32)

        choice = input("Please select an option: ").strip()

        if choice == "1":
            handle_check_balance(atm)
        elif choice == "2":
            handle_deposit(atm)
        elif choice == "3":
            handle_withdraw(atm)
        elif choice == "4":
            handle_transfer(atm)
        elif choice == "5":
            handle_change_pin(atm)
        elif choice == "6":
            handle_mini_statement(atm)
        elif choice == "7" and exit_opt == "8":
            prompt_account_selection(atm)
        elif choice == exit_opt:
            atm.eject_card()
            print("\nCard ejected. Thank you for banking with Apex National Bank!")
            break
        else:
            print("Invalid choice. Please select a valid number from the menu.")


def main() -> None:
    """Main application loop."""
    atm = create_demo_environment()
    print_banner()
    print_demo_credentials()

    while True:
        print("\n" + "=" * 45)
        print("       ATM MAIN CONSOLE - READY        ")
        print("=" * 45)
        print(" 1. Insert Card & Login")
        print(" 2. View Demo Credentials")
        print(" 3. View ATM Vault Status (Hardware Info)")
        print(" 4. Power Off ATM")
        print("=" * 45)

        action = input("Enter choice (1-4): ").strip()

        if action == "1":
            card_num = input("Enter Card Number: ").strip().replace("-", "").replace(" ", "")
            if not card_num:
                print("Error: Card number cannot be empty.")
                continue

            try:
                atm.insert_card(card_num)
            except (CardNotFoundError, CardBlockedError) as e:
                print(f"\n[CARD REJECTED]: {e}")
                continue

            # PIN Authentication Loop (Allows up to remaining attempts)
            authenticated = False
            while not authenticated:
                pin = input("Enter 4-digit PIN (or 'c' to cancel): ").strip()
                if pin.lower() == "c":
                    atm.eject_card()
                    print("Card returned to user.")
                    break

                try:
                    customer = atm.authenticate_pin(pin)
                    authenticated = True
                    print(f"\nAuthentication successful! Welcome, {customer.name}.")
                    run_atm_session(atm)
                except InvalidPINError as e:
                    print(f"\n[PIN ERROR]: {e}")
                except CardBlockedError as e:
                    print(f"\n[SECURITY ALERT]: {e}")
                    atm.eject_card()
                    break
                except ATMException as e:
                    print(f"\n[LOGIN ERROR]: {e}")
                    atm.eject_card()
                    break

        elif action == "2":
            print_demo_credentials()

        elif action == "3":
            print("\n" + "=" * 40)
            print("          ATM VAULT INVENTORY           ")
            print("=" * 40)
            for denom, count in sorted(atm.cash_inventory.items(), reverse=True):
                print(f"  Rs. {denom:>5,}: {count:>3} notes  (= Rs. {denom * count:>9,})")
            print("-" * 40)
            print(f"  Total Vault Cash: Rs. {atm.get_total_cash():,.2f}")
            print("=" * 40)

        elif action == "4":
            print("\nShutting down ATM System. Goodbye!")
            sys.exit(0)
        else:
            print("Invalid selection. Please choose 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()
