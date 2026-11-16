"""The domain of Euterpes, in pure Python.

Everything here uses the standard library only: no Qt, no numpy, no sound card. That keeps it
testable anywhere and portable to every platform Python runs on. ``tests/test_architecture.py``
enforces the rule.

Start with :mod:`euterpes.core.model`, the score that every other module produces or consumes.
"""
