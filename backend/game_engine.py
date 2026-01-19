# Tarek Chaalan
# Game engine for web blackjack

"""
Core game logic - handles all blackjack rules and state management.
"""

from typing import List, Dict, Optional, Tuple
import time
from .card import get_card_value, get_count_value, parse_card
from .deck import create_deck, draw_card, needs_reshuffle
from .models import (
    GameStatus, PlayerStatus, CardModel, HandModel, PlayerHandModel,
    PlayerModel, DealerModel, GameStateResponse
)
import uuid


class BlackjackGame:
    """Manages a single blackjack game session."""

    def __init__(self, player_names: List[str], room_code: Optional[str] = None):
        self.game_id = str(uuid.uuid4())
        self.room_code = room_code
        self.deck: List[str] = create_deck()
        self.players: List[Dict] = []
        self.dealer: Dict = {"hand": [], "value": 0}
        self.status = GameStatus.BETTING
        self.current_player_index = 0
        self.message = "Place your bets!"
        self.running_count = 0
        self.updated_at = time.time()

        # Initialize players
        for name in player_names:
            self.players.append(self._create_player(name))

    def _create_player(self, name: str, is_remote: bool = False) -> Dict:
        return {
            "name": name,
            "chips": 10000.0,
            "hands": [self._create_empty_hand()],
            "active_hand_index": 0,
            "player_token": str(uuid.uuid4()),
            "is_remote": is_remote
        }

    def _touch(self):
        self.updated_at = time.time()

    def _create_empty_hand(self) -> Dict:
        return {
            "hand": [],
            "value": 0,
            "is_soft": False,
            "bet": 0.0,
            "status": PlayerStatus.WAITING,
            "doubled": False,
            "is_split": False
        }

    def _get_active_hand(self, player: Dict) -> Dict:
        return player["hands"][player["active_hand_index"]]

    def _check_reshuffle(self) -> bool:
        """Check if deck needs reshuffling and reshuffle if needed."""
        if needs_reshuffle(self.deck):
            self.deck = create_deck()
            self.running_count = 0
            self.message = "New shoe shuffled!"
            return True
        return False

    def _draw_card(self) -> str:
        """Draw a card and update running count."""
        self._check_reshuffle()
        card = draw_card(self.deck)
        self.running_count += get_count_value(card)
        return card

    def _calculate_hand_value(self, hand: List[str]) -> Tuple[int, bool]:
        """Calculate hand value and whether it's soft."""
        value = 0
        aces = 0

        for card in hand:
            rank = card[:-1]
            if rank == "A":
                aces += 1
            else:
                value += get_card_value(card, value)

        # Add aces
        is_soft = False
        for _ in range(aces):
            if value + 11 <= 21:
                value += 11
                is_soft = True
            else:
                value += 1

        # Adjust if bust with soft hand
        while value > 21 and is_soft:
            value -= 10
            is_soft = False
            # Check if there's another ace counted as 11
            if value <= 21:
                for _ in range(aces - 1):
                    if value + 10 <= 21:
                        is_soft = True
                        break

        return value, is_soft

    def place_bet(self, player_index: int, amount: float, player_token: Optional[str] = None) -> bool:
        """Place a bet for a player. Returns True if successful."""
        if self.status != GameStatus.BETTING:
            self.message = "Not in betting phase!"
            return False

        if player_index < 0 or player_index >= len(self.players):
            self.message = "Invalid player!"
            return False

        player = self.players[player_index]
        if not self._validate_player_token(player, player_token):
            return False
        hand = player["hands"][0]

        if amount <= 0:
            self.message = "Bet must be positive!"
            return False

        if amount > player["chips"]:
            self.message = "Not enough chips!"
            return False

        if hand["bet"] > 0:
            self.message = "Bet already placed!"
            return False

        hand["bet"] = amount
        player["chips"] -= amount
        self.message = f"{player['name']} bets ${amount:.2f}"
        self._touch()

        # Check if all players have bet
        all_bet = all(p["hands"][0]["bet"] > 0 for p in self.players)
        if all_bet:
            self._deal_initial_cards()

        return True

    def _deal_initial_cards(self):
        """Deal initial 2 cards to each player and dealer."""
        # Deal to players
        for player in self.players:
            hand = player["hands"][0]
            hand["hand"] = [self._draw_card(), self._draw_card()]
            hand["value"], hand["is_soft"] = self._calculate_hand_value(hand["hand"])
            hand["status"] = PlayerStatus.PLAYING
            player["active_hand_index"] = 0

        # Deal to dealer
        self.dealer["hand"] = [self._draw_card(), self._draw_card()]
        self.dealer["value"], _ = self._calculate_hand_value(self.dealer["hand"])

        self.status = GameStatus.PLAYING
        self.current_player_index = 0
        self._check_player_blackjack()
        self._touch()

    def _check_player_blackjack(self):
        """Check if current player has blackjack."""
        player = self.players[self.current_player_index]
        hand = self._get_active_hand(player)
        if self._is_blackjack(hand):
            hand["status"] = PlayerStatus.BLACKJACK
            self.message = f"{player['name']} has Blackjack!"
            self._advance_turn()
        else:
            self.message = self._format_turn_message(player)

    def player_action(self, player_index: int, action: str, player_token: Optional[str] = None) -> bool:
        """Execute a player action (hit, stand, double, split)."""
        if self.status != GameStatus.PLAYING:
            self.message = "Not your turn!"
            return False
        if player_index != self.current_player_index:
            self.message = "Not your turn!"
            return False

        player = self.players[player_index]
        if not self._validate_player_token(player, player_token):
            return False
        hand = self._get_active_hand(player)

        if hand["status"] != PlayerStatus.PLAYING:
            self.message = "Hand cannot act!"
            return False

        if action == "hit":
            return self._player_hit(player, hand)
        elif action == "stand":
            return self._player_stand(player, hand)
        elif action == "double":
            return self._player_double(player, hand)
        elif action == "split":
            return self._player_split(player, hand)
        else:
            self.message = "Invalid action!"
            return False

    def _player_hit(self, player: Dict, hand: Dict) -> bool:
        """Player takes a hit."""
        card = self._draw_card()
        hand["hand"].append(card)
        hand["value"], hand["is_soft"] = self._calculate_hand_value(hand["hand"])

        if hand["value"] > 21:
            hand["status"] = PlayerStatus.BUST
            self.message = f"{player['name']} busts with {hand['value']}!"
            self._advance_turn()
        elif hand["value"] == 21:
            hand["status"] = PlayerStatus.STAND
            self.message = f"{player['name']} has 21!"
            self._advance_turn()
        else:
            self.message = f"{player['name']} hits - {hand['value']}"
        self._touch()

        return True

    def _player_stand(self, player: Dict, hand: Dict) -> bool:
        """Player stands."""
        hand["status"] = PlayerStatus.STAND
        self.message = f"{player['name']} stands with {hand['value']}"
        self._advance_turn()
        self._touch()
        return True

    def _player_double(self, player: Dict, hand: Dict) -> bool:
        """Player doubles down."""
        if len(hand["hand"]) != 2:
            self.message = "Can only double on first two cards!"
            return False

        if hand["bet"] > player["chips"]:
            self.message = "Not enough chips to double!"
            return False

        # Double the bet
        player["chips"] -= hand["bet"]
        hand["bet"] *= 2
        hand["doubled"] = True

        # Draw one card
        card = self._draw_card()
        hand["hand"].append(card)
        hand["value"], hand["is_soft"] = self._calculate_hand_value(hand["hand"])

        if hand["value"] > 21:
            hand["status"] = PlayerStatus.BUST
            self.message = f"{player['name']} doubles and busts!"
        else:
            hand["status"] = PlayerStatus.STAND
            self.message = f"{player['name']} doubles - {hand['value']}"

        self._advance_turn()
        self._touch()
        return True

    def _player_split(self, player: Dict, hand: Dict) -> bool:
        """Player splits their hand into two hands."""
        if len(hand["hand"]) != 2:
            self.message = "Can only split on first two cards!"
            return False

        if hand["is_split"]:
            self.message = "Hand already split!"
            return False

        if hand["bet"] > player["chips"]:
            self.message = "Not enough chips to split!"
            return False

        if not self._can_split_cards(hand["hand"][0], hand["hand"][1]):
            self.message = "Can only split matching ranks!"
            return False

        # Deduct chips for the new hand's bet
        player["chips"] -= hand["bet"]

        # Create new hand with second card
        new_hand = self._create_empty_hand()
        new_hand["bet"] = hand["bet"]
        new_hand["is_split"] = True

        second_card = hand["hand"].pop()
        new_hand["hand"].append(second_card)

        # Mark original as split
        hand["is_split"] = True

        # Draw one card for each hand
        hand["hand"].append(self._draw_card())
        new_hand["hand"].append(self._draw_card())

        hand["value"], hand["is_soft"] = self._calculate_hand_value(hand["hand"])
        new_hand["value"], new_hand["is_soft"] = self._calculate_hand_value(new_hand["hand"])
        hand["status"] = PlayerStatus.PLAYING
        new_hand["status"] = PlayerStatus.PLAYING

        player["hands"].insert(player["active_hand_index"] + 1, new_hand)
        self.message = f"{player['name']} splits"

        if hand["value"] == 21:
            hand["status"] = PlayerStatus.STAND
            self._advance_turn()

        self._touch()
        return True

    def _can_split_cards(self, first_card: str, second_card: str) -> bool:
        return first_card[:-1] == second_card[:-1]

    def _format_turn_message(self, player: Dict) -> str:
        hand_count = len(player["hands"])
        hand_number = player["active_hand_index"] + 1
        if hand_count > 1:
            return f"{player['name']}'s turn (Hand {hand_number})"
        return f"{player['name']}'s turn"

    def _next_playable_hand_index(self, player: Dict) -> Optional[int]:
        for idx, hand in enumerate(player["hands"]):
            if hand["status"] == PlayerStatus.PLAYING:
                return idx
        return None

    def _is_blackjack(self, hand: Dict) -> bool:
        return hand["value"] == 21 and len(hand["hand"]) == 2 and not hand.get("is_split", False)

    def _advance_turn(self):
        """Move to the next hand, player, or dealer's turn."""
        while self.current_player_index < len(self.players):
            player = self.players[self.current_player_index]
            next_hand_index = self._next_playable_hand_index(player)
            if next_hand_index is not None:
                player["active_hand_index"] = next_hand_index
                hand = player["hands"][next_hand_index]
                if self._is_blackjack(hand):
                    hand["status"] = PlayerStatus.BLACKJACK
                    self.message = f"{player['name']} has Blackjack!"
                    continue
                self.message = self._format_turn_message(player)
                return
            self.current_player_index += 1

        self._play_dealer_turn()

    def _validate_player_token(self, player: Dict, player_token: Optional[str]) -> bool:
        if not player_token:
            self.message = "Player token required!"
            return False
        if player_token != player.get("player_token"):
            self.message = "Invalid player token!"
            return False
        return True

    def _play_dealer_turn(self):
        """Play out the dealer's hand."""
        self.status = GameStatus.DEALER_TURN

        # Check if all players busted
        all_busted = all(
            hand["status"] == PlayerStatus.BUST
            for player in self.players
            for hand in player["hands"]
        )
        if all_busted:
            self.message = "All players busted - Dealer wins!"
            self._evaluate_results()
            return

        # Dealer draws to 17
        while self.dealer["value"] < 17:
            card = self._draw_card()
            self.dealer["hand"].append(card)
            self.dealer["value"], _ = self._calculate_hand_value(self.dealer["hand"])

        if self.dealer["value"] > 21:
            self.message = f"Dealer busts with {self.dealer['value']}!"
        else:
            self.message = f"Dealer stands with {self.dealer['value']}"

        self._evaluate_results()
        self._touch()

    def _evaluate_results(self):
        """Evaluate and pay out results."""
        self.status = GameStatus.ROUND_OVER
        dealer_value = self.dealer["value"]
        dealer_bust = dealer_value > 21

        for player in self.players:
            for hand in player["hands"]:
                if hand["status"] == PlayerStatus.BUST:
                    hand["status"] = PlayerStatus.LOSE
                    continue

                player_value = hand["value"]
                bet = hand["bet"]

                # Check for blackjack
                is_blackjack = self._is_blackjack(hand)

                if is_blackjack and not (dealer_value == 21 and len(self.dealer["hand"]) == 2):
                    # Blackjack pays 3:2
                    player["chips"] += bet * 2.5
                    hand["status"] = PlayerStatus.BLACKJACK
                elif dealer_bust:
                    player["chips"] += bet * 2
                    hand["status"] = PlayerStatus.WIN_DOUBLE if hand["doubled"] else PlayerStatus.WIN
                elif player_value > dealer_value:
                    player["chips"] += bet * 2
                    hand["status"] = PlayerStatus.WIN_DOUBLE if hand["doubled"] else PlayerStatus.WIN
                elif player_value == dealer_value:
                    player["chips"] += bet  # Push - return bet
                    hand["status"] = PlayerStatus.PUSH
                else:
                    hand["status"] = PlayerStatus.LOSE

        self.message = "Round over! Start a new round or cash out."
        self._touch()

    def new_round(self) -> bool:
        """Start a new round."""
        if self.status not in [GameStatus.ROUND_OVER, GameStatus.BETTING]:
            self.message = "Cannot start new round now!"
            return False

        # Check if any player has chips
        active_players = [p for p in self.players if p["chips"] > 0]
        if not active_players:
            self.status = GameStatus.GAME_OVER
            self.message = "Game over - all players are out of chips!"
            return False

        # Reset for new round
        for player in self.players:
            player["hands"] = [self._create_empty_hand()]
            player["active_hand_index"] = 0

        self.dealer = {"hand": [], "value": 0}
        self.status = GameStatus.BETTING
        self.current_player_index = 0
        self.message = "Place your bets!"
        self._touch()

        return True

    def get_state(
        self,
        show_count: bool = False,
        viewer_index: Optional[int] = None,
        viewer_token: Optional[str] = None,
        include_local_tokens: bool = False
    ) -> GameStateResponse:
        """Get the current game state for API response."""
        # Convert players to models
        player_models = []
        for p in self.players:
            hand_models = []
            for h in p["hands"]:
                hand_models.append(PlayerHandModel(
                    cards=[CardModel(**parse_card(c)) for c in h["hand"]],
                    value=h["value"],
                    is_soft=h.get("is_soft", False),
                    bet=h["bet"],
                    status=h["status"],
                    doubled=h["doubled"],
                    is_split=h.get("is_split", False)
                ))
            player_models.append(PlayerModel(
                name=p["name"],
                chips=p["chips"],
                hands=hand_models,
                active_hand_index=p.get("active_hand_index", 0)
            ))

        # Convert dealer - hide hole card if not dealer's turn yet
        show_hole = self.status in [GameStatus.DEALER_TURN, GameStatus.ROUND_OVER, GameStatus.GAME_OVER]
        dealer_cards = []
        for i, c in enumerate(self.dealer["hand"]):
            if i == 1 and not show_hole:
                # Hidden card
                dealer_cards.append(CardModel(display="??", rank="?", suit="?"))
            else:
                dealer_cards.append(CardModel(**parse_card(c)))

        # Calculate visible dealer value
        if show_hole:
            dealer_value = self.dealer["value"]
        elif self.dealer["hand"]:
            dealer_value, _ = self._calculate_hand_value([self.dealer["hand"][0]])
        else:
            dealer_value = 0

        dealer_model = DealerModel(
            hand=HandModel(cards=dealer_cards, value=dealer_value),
            show_hole_card=show_hole
        )

        return GameStateResponse(
            game_id=self.game_id,
            room_code=self.room_code,
            viewer_index=viewer_index,
            viewer_token=viewer_token,
            local_player_tokens=[p["player_token"] for p in self.players] if include_local_tokens else None,
            updated_at=self.updated_at,
            status=self.status,
            players=player_models,
            dealer=dealer_model,
            current_player_index=self.current_player_index,
            message=self.message,
            running_count=self.running_count if show_count else 0,
            cards_remaining=len(self.deck)
        )

    def add_player(self, player_name: str) -> Tuple[bool, Optional[int], Optional[str]]:
        """Add a player before betting starts."""
        if self.status != GameStatus.BETTING:
            self.message = "Cannot join after betting starts!"
            return False, None, None

        if any(p["hands"][0]["bet"] > 0 for p in self.players):
            self.message = "Cannot join after bets are placed!"
            return False, None, None

        player = self._create_player(player_name, is_remote=True)
        self.players.append(player)
        self._touch()
        return True, len(self.players) - 1, player["player_token"]
