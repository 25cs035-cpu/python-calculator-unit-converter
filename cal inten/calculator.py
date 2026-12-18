"""
Interactive Calculator & Unit Converter
=======================================

A command-line tool with three modules:

1. Calculator  - evaluates full expressions such as ``(12 + 3) * 4 / 5``,
                 supports ``ans`` (previous result) and rejects unsafe input.
2. Currency    - converts between currencies using a configurable rate table.
3. Units       - converts length, weight and temperature.

Usage:
    python calculator.py

Tip: type ``b`` at any prompt (except the main menu) to go back.
"""

from __future__ import annotations

import ast
import math
import operator
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Callable

# =====================================================================
# Configuration (change values here, in one place)
# =====================================================================

MAX_EXPONENT = 1000          # protects against huge calculations like 9**999999
HISTORY_LIMIT = 50           # number of entries kept in session history

# Value of 1 unit of each currency in INR.
# These are SAMPLE rates - update them (menu option 2 -> update rate).
CURRENCY_RATES_TO_INR: dict[str, float] = {
    "INR": 1.0,
    "USD": 83.0,
    "EUR": 90.0,
    "GBP": 105.0,
    "JPY": 0.55,
    "AED": 22.6,
}

# Linear unit tables: every unit is stored as "how many base units it is".
# Length base = metre, weight base = kilogram.
LENGTH_UNITS: dict[str, float] = {
    "mm": 0.001,
    "cm": 0.01,
    "m": 1.0,
    "km": 1000.0,
    "in": 0.0254,
    "ft": 0.3048,
    "yd": 0.9144,
    "mi": 1609.344,
}

WEIGHT_UNITS: dict[str, float] = {
    "mg": 0.000001,
    "g": 0.001,
    "kg": 1.0,
    "oz": 0.028349523125,
    "lb": 0.45359237,
    "t": 1000.0,
}

TEMPERATURE_UNITS: tuple[str, ...] = ("c", "f", "k")

LINEAR_CATEGORIES: dict[str, dict[str, float]] = {
    "length": LENGTH_UNITS,
    "weight": WEIGHT_UNITS,
}


# =====================================================================
# Errors and small utilities
# =====================================================================

class CalculationError(Exception):
    """Raised when an expression or conversion cannot be completed."""


class BackToMenu(Exception):
    """Raised when the user types 'b' to return to the previous menu."""


def format_number(value: float) -> str:
    """Format a number for display (thousands separators, no trailing zeros)."""
    if isinstance(value, int):
        return f"{value:,}"
    if value == int(value) and abs(value) < 1e15:
        return f"{int(value):,}"
    return f"{value:,.6f}".rstrip("0").rstrip(".")


@dataclass
class Session:
    """Holds state for one run of the program."""

    last_result: float | None = None
    history: list[str] = field(default_factory=list)

    def record(self, entry: str) -> None:
        self.history.append(entry)
        del self.history[:-HISTORY_LIMIT]


# =====================================================================
# Input helpers
# =====================================================================

def prompt_text(message: str, allow_back: bool = True) -> str:
    """Read a line of text. Typing 'b' or 'back' returns to the menu."""
    text = input(message).strip()
    if allow_back and text.lower() in {"b", "back"}:
        raise BackToMenu
    return text


def prompt_number(
    message: str,
    minimum: float | None = None,
    positive_only: bool = False,
) -> float:
    """Keep asking until the user enters a valid finite number."""
    while True:
        text = prompt_text(message)
        try:
            value = float(text.replace(",", ""))
        except ValueError:
            print("  Please enter a valid number (example: 25 or 3.5).")
            continue
        if not math.isfinite(value):
            print("  Please enter a finite number.")
        elif minimum is not None and value < minimum:
            print(f"  Value must be at least {format_number(minimum)}.")
        elif positive_only and value <= 0:
            print("  Value must be greater than zero.")
        else:
            return value


def prompt_choice(
    message: str,
    options: Iterable[str],
    allow_back: bool = True,
) -> str:
    """Ask until the user picks one of the options (case-insensitive).

    Returns the option exactly as it appears in ``options``.
    """
    lookup = {option.lower(): option for option in options}
    while True:
        text = prompt_text(message, allow_back).lower()
        if text in lookup:
            return lookup[text]
        print(f"  Invalid choice. Options: {', '.join(lookup.values())}")


# =====================================================================
# 1. Calculator (safe expression evaluator)
# =====================================================================

_BINARY_OPERATORS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPERATORS: dict[type, Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate_node(node: ast.AST) -> float:
    """Recursively evaluate a parsed expression. Only maths is allowed."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise CalculationError("Only numbers are allowed.")

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand))

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise CalculationError(f"Exponent too large (limit is {MAX_EXPONENT}).")
        try:
            result = _BINARY_OPERATORS[type(node.op)](left, right)
        except ZeroDivisionError:
            raise CalculationError("Cannot divide by zero.") from None
        except OverflowError:
            raise CalculationError("Result is too large.") from None

        if isinstance(result, complex):
            raise CalculationError("Result is not a real number.")
        return result

    raise CalculationError("Unsupported expression. Use numbers and + - * / // % ** ( ).")


def evaluate_expression(expression: str, ans: float | None = None) -> float:
    """Safely evaluate a maths expression.

    ``ans`` in the expression is replaced by the previous result.

    >>> evaluate_expression("2 + 3 * 4")
    14
    >>> evaluate_expression("ans * 2", ans=5)
    10
    """
    expression = expression.strip()
    if not expression:
        raise CalculationError("Please enter an expression.")

    if re.search(r"\bans\b", expression, flags=re.IGNORECASE):
        if ans is None:
            raise CalculationError("No previous result yet, so 'ans' is not available.")
        expression = re.sub(
            r"\bans\b", f"({ans!r})", expression, flags=re.IGNORECASE
        )

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        raise CalculationError("Invalid expression. Check your brackets and operators.") from None

    result = _evaluate_node(tree.body)
    if isinstance(result, float) and not math.isfinite(result):
        raise CalculationError("Result is too large.")
    return result


def run_calculator(session: Session) -> None:
    print("\n--- Calculator ---")
    print("Type an expression, e.g. (12 + 3) * 4 / 5")
    print("Operators: + - * / // % **   |   'ans' = previous result   |   'b' = back")

    while True:
        text = prompt_text("calc> ")
        if not text:
            continue
        try:
            result = evaluate_expression(text, session.last_result)
        except CalculationError as error:
            print(f"  Error: {error}")
            continue

        session.last_result = result
        session.record(f"{text} = {format_number(result)}")
        print(f"  = {format_number(result)}")


# =====================================================================
# 2. Currency converter
# =====================================================================

def convert_currency(
    amount: float,
    from_code: str,
    to_code: str,
    rates: dict[str, float] | None = None,
) -> float:
    """Convert an amount between two currencies (via INR)."""
    rates = rates if rates is not None else CURRENCY_RATES_TO_INR
    if from_code not in rates or to_code not in rates:
        raise CalculationError("Unknown currency code.")
    return amount * rates[from_code] / rates[to_code]


def _show_rates() -> None:
    print("  Current rates (1 unit = ? INR):")
    for code, rate in CURRENCY_RATES_TO_INR.items():
        print(f"    {code}: {rate:g}")


def run_currency_converter(session: Session) -> None:
    print("\n--- Currency Converter ---")
    print("(Rates are sample values. Use option 2 to update them.)")

    while True:
        print("\n1. Convert    2. Update a rate    3. Show rates    b. Back")
        choice = prompt_choice("Choose: ", ["1", "2", "3"])
        codes = list(CURRENCY_RATES_TO_INR)

        if choice == "1":
            print("  Currencies:", ", ".join(codes))
            from_code = prompt_choice("  From: ", codes).upper()
            to_code = prompt_choice("  To:   ", codes).upper()
            amount = prompt_number("  Amount: ", minimum=0)
            result = convert_currency(amount, from_code, to_code)
            line = (
                f"{format_number(round(amount, 2))} {from_code} = "
                f"{result:,.2f} {to_code}"
            )
            print(f"  {line}")
            session.record(line)
        elif choice == "2":
            code = prompt_choice("  Currency to update: ", codes)
            rate = prompt_number(f"  New value of 1 {code} in INR: ", positive_only=True)
            CURRENCY_RATES_TO_INR[code] = rate
            print(f"  Updated: 1 {code} = {rate:g} INR")
        else:
            _show_rates()


# =====================================================================
# 3. Unit converter
# =====================================================================

def convert_linear(
    value: float, from_unit: str, to_unit: str, table: dict[str, float]
) -> float:
    """Convert between units that scale linearly (length, weight)."""
    if from_unit not in table or to_unit not in table:
        raise CalculationError("Unknown unit.")
    return value * table[from_unit] / table[to_unit]


def convert_temperature(value: float, from_unit: str, to_unit: str) -> float:
    """Convert between Celsius (c), Fahrenheit (f) and Kelvin (k)."""
    if from_unit not in TEMPERATURE_UNITS or to_unit not in TEMPERATURE_UNITS:
        raise CalculationError("Unknown temperature unit.")

    # Step 1: convert to Celsius
    if from_unit == "c":
        celsius = value
    elif from_unit == "f":
        celsius = (value - 32) * 5 / 9
    else:
        celsius = value - 273.15

    if celsius < -273.15:
        raise CalculationError("Temperature cannot be below absolute zero.")

    # Step 2: convert from Celsius to the target
    if to_unit == "c":
        return celsius
    if to_unit == "f":
        return celsius * 9 / 5 + 32
    return celsius + 273.15


def run_unit_converter(session: Session) -> None:
    print("\n--- Unit Converter ---")
    categories = [*LINEAR_CATEGORIES, "temperature"]

    while True:
        print("\nCategories:", ", ".join(categories), "  (b = back)")
        category = prompt_choice("Category: ", categories)

        if category == "temperature":
            units: Iterable[str] = TEMPERATURE_UNITS
            print("Units: c = Celsius, f = Fahrenheit, k = Kelvin")
        else:
            units = LINEAR_CATEGORIES[category]
            print("Units:", ", ".join(units))

        from_unit = prompt_choice("  From unit: ", units)
        to_unit = prompt_choice("  To unit:   ", units)
        value = prompt_number("  Value: ")

        try:
            if category == "temperature":
                result = convert_temperature(value, from_unit, to_unit)
            else:
                result = convert_linear(
                    value, from_unit, to_unit, LINEAR_CATEGORIES[category]
                )
        except CalculationError as error:
            print(f"  Error: {error}")
            continue

        line = f"{format_number(value)} {from_unit} = {format_number(round(result, 6))} {to_unit}"
        print(f"  {line}")
        session.record(line)


# =====================================================================
# History and main menu
# =====================================================================

def show_history(session: Session) -> None:
    print("\n--- History ---")
    if not session.history:
        print("  Nothing yet. Do a calculation or conversion first.")
        return
    for number, entry in enumerate(session.history, start=1):
        print(f"  {number:>2}. {entry}")


MENU_ACTIONS: dict[str, tuple[str, Callable[[Session], None]]] = {
    "1": ("Calculator", run_calculator),
    "2": ("Currency converter", run_currency_converter),
    "3": ("Unit converter", run_unit_converter),
    "4": ("History", show_history),
}


def main() -> None:
    session = Session()
    print("=" * 44)
    print("   Interactive Calculator & Unit Converter")
    print("=" * 44)

    try:
        while True:
            print("\nMAIN MENU")
            for key, (label, _) in MENU_ACTIONS.items():
                print(f"  {key}. {label}")
            print("  5. Exit")

            choice = prompt_choice(
                "Select an option (1-5): ", [*MENU_ACTIONS, "5"], allow_back=False
            )
            if choice == "5":
                break

            try:
                MENU_ACTIONS[choice][1](session)
            except BackToMenu:
                print("  Returning to main menu...")
    except (KeyboardInterrupt, EOFError):
        print()

    print("Thank you for using the program. Goodbye!")


if __name__ == "__main__":
    main()
