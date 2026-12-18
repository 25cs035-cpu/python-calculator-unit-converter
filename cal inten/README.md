# Interactive Calculator & Unit Converter

A command-line Python tool that combines a safe expression calculator, a currency converter and a unit converter.

## Features

- **Calculator**: evaluates full expressions such as `(12 + 3) * 4 / 5`
  - Operators: `+ - * / // % **` and brackets
  - `ans` reuses the previous result
  - Safe parser (no `eval`), so unsafe input is rejected
- **Currency converter**: INR, USD, EUR, GBP, JPY, AED, with rates you can update while the program runs
- **Unit converter**:
  - Length: mm, cm, m, km, in, ft, yd, mi
  - Weight: mg, g, kg, oz, lb, t
  - Temperature: Celsius, Fahrenheit, Kelvin
- **Session history** of all calculations and conversions
- Input validation everywhere; the program never crashes on bad input

## Requirements

Python 3.10 or newer. No external packages.

## How to run

```bash
python calculator.py
```

Type `b` at any prompt (except the main menu) to go back.

## Example session

```
calc> (12 + 3) * 4 / 5
  = 12
calc> ans ** 2
  = 144
```

## Run the tests

```bash
python -m unittest -v
```

## Project structure

```
calculator.py        # the program
test_calculator.py   # unit tests
README.md            # this file
```

## Notes

- Currency rates are sample values stored in `CURRENCY_RATES_TO_INR`. Update them in the code or from the menu.
- Conversion factors live in dictionaries at the top of `calculator.py`, so they can be changed in one place.
