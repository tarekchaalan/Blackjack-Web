# Tarek Chaalan
# Deck module for web blackjack

"""
Deck creation, shuffling, and card drawing.
"""

from typing import List, Tuple
import random

SUITS: List[str] = ["♠", "♥", "♦", "♣"]
RANKS: List[str] = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def create_deck(num_decks: int = 6) -> List[str]:
    """
    Build a shuffled shoe from multiple decks.
    Default is 6 decks (312 cards) for online play.
    """
    deck = [f"{rank}{suit}" for _ in range(num_decks) for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def draw_card(deck: List[str]) -> str:
    """Remove and return the next card from the shoe."""
    if not deck:
        raise ValueError("Deck is empty")
    return deck.pop()


def needs_reshuffle(deck: List[str], threshold: int = 52) -> bool:
    """Check if deck needs reshuffling (less than threshold cards)."""
    return len(deck) < threshold
