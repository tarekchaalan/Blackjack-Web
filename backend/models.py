# Tarek Chaalan
# Pydantic models for API

"""
Data models for game state and API requests/responses.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from enum import Enum


class GameStatus(str, Enum):
    BETTING = "betting"
    PLAYING = "playing"
    DEALER_TURN = "dealer_turn"
    ROUND_OVER = "round_over"
    GAME_OVER = "game_over"


class PlayerStatus(str, Enum):
    WAITING = "waiting"
    PLAYING = "playing"
    STAND = "stand"
    BUST = "bust"
    BLACKJACK = "blackjack"
    WIN = "win"
    LOSE = "lose"
    PUSH = "push"
    WIN_DOUBLE = "win_double"


class CardModel(BaseModel):
    display: str
    rank: str
    suit: str


class HandModel(BaseModel):
    cards: List[CardModel] = []
    value: int = 0
    is_soft: bool = False  # True if hand contains an ace counted as 11


class PlayerHandModel(BaseModel):
    cards: List[CardModel] = []
    value: int = 0
    is_soft: bool = False
    bet: float = 0.0
    status: PlayerStatus = PlayerStatus.WAITING
    doubled: bool = False
    is_split: bool = False


class PlayerModel(BaseModel):
    name: str
    chips: float = 10000.0
    hands: List[PlayerHandModel] = Field(default_factory=list)
    active_hand_index: int = 0


class DealerModel(BaseModel):
    hand: HandModel = Field(default_factory=HandModel)
    show_hole_card: bool = False


class GameStateResponse(BaseModel):
    game_id: str
    room_code: Optional[str] = None
    viewer_index: Optional[int] = None
    viewer_token: Optional[str] = None
    local_player_tokens: Optional[List[str]] = None
    updated_at: float = 0.0
    status: GameStatus
    players: List[PlayerModel]
    dealer: DealerModel
    current_player_index: int = 0
    message: str = ""
    running_count: int = 0
    cards_remaining: int = 0


# Request models
class NewGameRequest(BaseModel):
    player_names: List[str] = ["Player 1"]


class BetRequest(BaseModel):
    player_index: int
    amount: float
    player_token: Optional[str] = None


class ActionRequest(BaseModel):
    player_index: int
    action: Literal["hit", "stand", "double", "split"]
    player_token: Optional[str] = None


class JoinRoomRequest(BaseModel):
    room_code: str
    player_name: str
