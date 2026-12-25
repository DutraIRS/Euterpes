"""The staff's tools as pure data (ADR 9 §8, ADR 11).

The interface hit-tests and draws; this package decides: what is armed and chosen, what a tool
writes, what a click on a bar does. All of it takes and gives plain, Qt-free values, so the Qt
desktop and the Android (Compose) app make the same decisions instead of each its own.
"""
