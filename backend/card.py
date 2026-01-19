# Tarek Chaalan
# Card module for web blackjack

"""
Card value calculations and Hi-Lo counting.
"""

from typing import Optional

FACE_CARD_VALUES = {"K": 10, "Q": 10, "J": 10}


def get_card_value(card: str, current_hand_value: int = 0) -> int:
    """
    Return the numeric value of a card.
    - For non-ace ranks: J/Q/K → 10, numeric ranks → their integer value.
    - For aces: returns 11 if it does not bust given current_hand_value, else 1.
    """
    rank = card[:-1]
    if rank in FACE_CARD_VALUES:
        return 10
    if rank == "A":
        return 11 if current_hand_value + 11 <= 21 else 1
    try:
        return int(rank)
    except ValueError as exc:
        raise ValueError(f"Invalid card rank: {rank!r} in card {card!r}") from exc


def get_count_value(card: str) -> int:
    """
    Return the card counting value for Hi-Lo system.
    2-6: +1 (low cards favor player when removed)
    7-9: 0
    10-A: -1 (high cards favor dealer when removed)
    """
    rank = card[:-1]
    if rank in ["2", "3", "4", "5", "6"]:
        return 1
    if rank in ["7", "8", "9"]:
        return 0
    if rank in ["10", "J", "Q", "K", "A"]:
        return -1
    return 0


def parse_card(card: str) -> dict:
    """Parse a card string into rank and suit."""
    rank = card[:-1]
    suit = card[-1]
    return {"rank": rank, "suit": suit, "display": card}
