"""Unit tests for calculator.py. Run with:  python -m unittest -v"""

import unittest

from calculator import (
    CURRENCY_RATES_TO_INR,
    LENGTH_UNITS,
    WEIGHT_UNITS,
    CalculationError,
    convert_currency,
    convert_linear,
    convert_temperature,
    evaluate_expression,
    format_number,
)


class TestExpressions(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(evaluate_expression("2 + 3 * 4"), 14)

    def test_brackets(self):
        self.assertEqual(evaluate_expression("(2 + 3) * 4"), 20)

    def test_operators(self):
        self.assertEqual(evaluate_expression("2 ** 3"), 8)
        self.assertEqual(evaluate_expression("10 / 4"), 2.5)
        self.assertEqual(evaluate_expression("10 // 3"), 3)
        self.assertEqual(evaluate_expression("7 % 3"), 1)
        self.assertEqual(evaluate_expression("-5 + 2"), -3)

    def test_ans(self):
        self.assertEqual(evaluate_expression("ans * 2", ans=5), 10)

    def test_ans_without_previous_result(self):
        with self.assertRaises(CalculationError):
            evaluate_expression("ans + 1")

    def test_divide_by_zero(self):
        with self.assertRaises(CalculationError):
            evaluate_expression("5 / 0")
        with self.assertRaises(CalculationError):
            evaluate_expression("5 % 0")

    def test_rejects_unsafe_input(self):
        for bad in ["__import__('os')", "print(1)", "'a' * 3", "1; 2", "abc"]:
            with self.assertRaises(CalculationError):
                evaluate_expression(bad)

    def test_rejects_huge_exponent(self):
        with self.assertRaises(CalculationError):
            evaluate_expression("9 ** 99999")

    def test_rejects_complex_result(self):
        with self.assertRaises(CalculationError):
            evaluate_expression("(-8) ** 0.5")

    def test_empty_expression(self):
        with self.assertRaises(CalculationError):
            evaluate_expression("   ")


class TestCurrency(unittest.TestCase):
    def test_to_inr(self):
        self.assertAlmostEqual(
            convert_currency(1, "USD", "INR"), CURRENCY_RATES_TO_INR["USD"]
        )

    def test_round_trip(self):
        there = convert_currency(100, "USD", "EUR")
        back = convert_currency(there, "EUR", "USD")
        self.assertAlmostEqual(back, 100)

    def test_same_currency(self):
        self.assertAlmostEqual(convert_currency(50, "GBP", "GBP"), 50)

    def test_unknown_currency(self):
        with self.assertRaises(CalculationError):
            convert_currency(10, "USD", "XXX")


class TestUnits(unittest.TestCase):
    def test_km_to_miles(self):
        self.assertAlmostEqual(convert_linear(1, "km", "mi", LENGTH_UNITS), 0.621371, places=5)

    def test_kg_to_pounds(self):
        self.assertAlmostEqual(convert_linear(1, "kg", "lb", WEIGHT_UNITS), 2.20462, places=4)

    def test_unknown_unit(self):
        with self.assertRaises(CalculationError):
            convert_linear(1, "km", "parsec", LENGTH_UNITS)

    def test_temperature(self):
        self.assertAlmostEqual(convert_temperature(100, "c", "f"), 212)
        self.assertAlmostEqual(convert_temperature(32, "f", "c"), 0)
        self.assertAlmostEqual(convert_temperature(0, "c", "k"), 273.15)

    def test_below_absolute_zero(self):
        with self.assertRaises(CalculationError):
            convert_temperature(-300, "c", "f")


class TestFormatting(unittest.TestCase):
    def test_format_number(self):
        self.assertEqual(format_number(1234567), "1,234,567")
        self.assertEqual(format_number(2.0), "2")
        self.assertEqual(format_number(2.5), "2.5")


if __name__ == "__main__":
    unittest.main()
