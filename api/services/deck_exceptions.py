"""Deck-build failures that leave the catalog unchanged."""


class DeckUnavailable(Exception):
    """The catalog or the provider could not produce a deck. Nothing was saved."""


class NoMatchingWords(Exception):
    """No retrieved id survived. Nothing was saved."""
