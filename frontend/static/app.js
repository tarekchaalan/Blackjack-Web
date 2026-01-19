// Blackjack Web - Frontend Application
// by Tarek Chaalan

const API_BASE = "/api";
const DECK_VARIANT = "minimal"; // "minimal" | "with_pictures"
const CARD_BACK_SRC = "static/deck/playing-cards-back-side.png";

// Game state
let gameState = null;
let gameId = null;
let viewerIndex = null;
let viewerToken = null;
let localPlayerTokens = null;
let lastDealerRenderKey = "";
let lastPlayersRenderKey = "";
let watchActive = false;
let lastUpdatedAt = 0;
const playerHandKeys = new Map();
let lastDealerShowHole = false;
let lastDealerCards = [];
let dealerTimers = [];
let hasRenderedOnce = false;
let bettingPlayerIndex = 0;

// DOM Elements
const screens = {
  start: document.getElementById("start-screen"),
  game: document.getElementById("game-screen"),
};

const elements = {
  playerList: document.getElementById("player-list"),
  addPlayerBtn: document.getElementById("add-player-btn"),
  startBtn: document.getElementById("start-btn"),
  joinBtn: document.getElementById("join-btn"),
  roomCodeInput: document.getElementById("room-code"),
  dealerCards: document.getElementById("dealer-cards"),
  dealerValue: document.getElementById("dealer-value"),
  playersContainer: document.getElementById("players-container"),
  roomCodeDisplay: document.getElementById("room-code-display"),
  gameMessage: document.getElementById("game-message"),
  messageArea: document.getElementById("message-area"),
  betInput: document.getElementById("bet-input"),
  placeBetBtn: document.getElementById("place-bet-btn"),
  hitBtn: document.getElementById("hit-btn"),
  standBtn: document.getElementById("stand-btn"),
  doubleBtn: document.getElementById("double-btn"),
  splitBtn: document.getElementById("split-btn"),
  newRoundBtn: document.getElementById("new-round-btn"),
  newGameBtn: document.getElementById("new-game-btn"),
  bettingControls: document.getElementById("betting-controls"),
  actionControls: document.getElementById("action-controls"),
  roundOverControls: document.getElementById("round-over-controls"),
  countDisplay: document.getElementById("count-display"),
  runningCount: document.getElementById("running-count"),
};

// Chip buttons
document.querySelectorAll(".chip-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const amount = parseInt(btn.dataset.amount);
    elements.betInput.value = amount;
  });
});

// Start Game
elements.startBtn.addEventListener("click", startGame);
elements.joinBtn.addEventListener("click", joinRoom);
elements.addPlayerBtn.addEventListener("click", () => {
  addPlayerInput(`Player ${getPlayerInputs().length + 1}`);
});

// Game Actions
elements.placeBetBtn.addEventListener("click", placeBet);
elements.hitBtn.addEventListener("click", () => playerAction("hit"));
elements.standBtn.addEventListener("click", () => playerAction("stand"));
elements.doubleBtn.addEventListener("click", () => playerAction("double"));
elements.splitBtn.addEventListener("click", () => playerAction("split"));
elements.newRoundBtn.addEventListener("click", newRound);
elements.newGameBtn.addEventListener("click", () => {
  showScreen("start");
  gameId = null;
  gameState = null;
  viewerIndex = null;
  viewerToken = null;
  localPlayerTokens = null;
  stopAutoRefresh();
  lastDealerRenderKey = "";
  lastPlayersRenderKey = "";
  playerHandKeys.clear();
  lastDealerShowHole = false;
  lastDealerCards = [];
  dealerTimers.forEach((timer) => clearTimeout(timer));
  dealerTimers = [];
  hasRenderedOnce = false;
  bettingPlayerIndex = 0;
});

// Keyboard shortcuts
document.addEventListener("keydown", (e) => {
  if (!gameState || gameState.status !== "playing") return;
  if (!isViewerTurn()) return;

  switch (e.key.toLowerCase()) {
    case "h":
      playerAction("hit");
      break;
    case "s":
      playerAction("stand");
      break;
    case "d":
      playerAction("double");
      break;
  }
});

// Toggle count display with 'c' key
document.addEventListener("keydown", (e) => {
  if (e.key.toLowerCase() === "c") {
    elements.countDisplay.classList.toggle("hidden");
  }
});

// API Functions
async function apiCall(endpoint, method = "GET", body = null) {
  const options = {
    method,
    headers: {
      "Content-Type": "application/json",
    },
  };

  if (body) {
    options.body = JSON.stringify(body);
  }

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "API Error");
    }

    return data;
  } catch (error) {
    console.error("API Error:", error);
    showMessage(error.message, "danger");
    throw error;
  }
}

async function startGame() {
  const playerNames = getPlayerNames();

  try {
    gameState = await apiCall("/game/new", "POST", {
      player_names: playerNames,
    });
    gameId = gameState.game_id;
    viewerIndex = null;
    viewerToken = null;
    localPlayerTokens = gameState.local_player_tokens || [];
    lastDealerRenderKey = "";
    lastPlayersRenderKey = "";
    playerHandKeys.clear();
    lastDealerShowHole = false;
    lastDealerCards = [];
    dealerTimers.forEach((timer) => clearTimeout(timer));
    dealerTimers = [];
    lastUpdatedAt = gameState.updated_at || 0;
    hasRenderedOnce = false;
    bettingPlayerIndex = 0;

    showScreen("game");
    updateUI();
    startAutoRefresh();
  } catch (error) {
    console.error("Failed to start game:", error);
  }
}

async function joinRoom() {
  const roomCode = elements.roomCodeInput.value.trim();
  const playerName = getPlayerNames()[0] || "Player";

  if (!roomCode) {
    showMessage("Enter a room code to join", "warning");
    return;
  }

  try {
    gameState = await apiCall("/room/join", "POST", {
      room_code: roomCode,
      player_name: playerName,
    });
    gameId = gameState.game_id;
    viewerIndex = gameState.viewer_index ?? null;
    viewerToken = gameState.viewer_token ?? null;
    localPlayerTokens = null;
    lastDealerRenderKey = "";
    lastPlayersRenderKey = "";
    playerHandKeys.clear();
    lastDealerShowHole = false;
    lastDealerCards = [];
    dealerTimers.forEach((timer) => clearTimeout(timer));
    dealerTimers = [];
    lastUpdatedAt = gameState.updated_at || 0;
    hasRenderedOnce = false;
    bettingPlayerIndex = 0;

    showScreen("game");
    updateUI();
    startAutoRefresh();
  } catch (error) {
    // Error already shown
  }
}

async function placeBet() {
  const amount = parseFloat(elements.betInput.value);

  if (!amount || amount <= 0) {
    showMessage("Please enter a valid bet amount", "warning");
    return;
  }

  try {
    gameState = await apiCall(`/game/${gameId}/bet`, "POST", {
      player_index: getBetPlayerIndex(),
      amount: amount,
      player_token: getTokenForPlayer(getBetPlayerIndex()),
    });
    lastUpdatedAt = gameState.updated_at || lastUpdatedAt;
    updateUI();
  } catch (error) {
    // Error already shown
  }
}

async function playerAction(action) {
  try {
    gameState = await apiCall(`/game/${gameId}/action`, "POST", {
      player_index: getActionPlayerIndex(),
      action: action,
      player_token: getTokenForPlayer(getActionPlayerIndex()),
    });
    lastUpdatedAt = gameState.updated_at || lastUpdatedAt;
    updateUI();
  } catch (error) {
    // Error already shown
  }
}

async function newRound() {
  try {
    gameState = await apiCall(`/game/${gameId}/new-round`, "POST");
    lastUpdatedAt = gameState.updated_at || lastUpdatedAt;
    updateUI();
  } catch (error) {
    // Error already shown
  }
}

async function refreshState(showCount = false) {
  if (!gameId) return;
  try {
    const response = await fetch(
      `${API_BASE}/game/${gameId}/watch?since=${lastUpdatedAt}&timeout=25&show_count=${showCount}`,
      { method: "GET" }
    );
    if (response.status === 204) {
      return;
    }
    const data = await response.json();
    gameState = data;
    lastUpdatedAt = gameState.updated_at || lastUpdatedAt;
    updateUI();
  } catch (error) {
    // Error already shown
  }
}

// UI Functions
function showScreen(screenName) {
  Object.values(screens).forEach((screen) => screen.classList.remove("active"));
  screens[screenName].classList.add("active");
}

function showMessage(message, type = "") {
  elements.gameMessage.textContent = message;
  elements.messageArea.className = "message-area";
  if (type) {
    elements.messageArea.classList.add(type);
  }
}

function createCardElement(card) {
  const cardEl = document.createElement("div");

  if (card.rank === "?") {
    cardEl.className = "card face-down";
    const backImg = document.createElement("img");
    backImg.className = "card-face";
    backImg.src = CARD_BACK_SRC;
    backImg.alt = "Hidden card";
    cardEl.appendChild(backImg);
    return cardEl;
  }

  cardEl.className = "card";
  const cardImg = document.createElement("img");
  cardImg.className = "card-face";
  cardImg.src = getCardImageSrc(card.rank, card.suit);
  cardImg.alt = `${card.rank} of ${getSuitName(card.suit)}`;
  cardEl.appendChild(cardImg);

  return cardEl;
}

function getCardImageSrc(rank, suit) {
  const rankName = getRankName(rank);
  const suitName = getSuitName(suit);
  return `static/deck/${DECK_VARIANT}/${rankName}_of_${suitName}.svg`;
}

function getRankName(rank) {
  switch (rank) {
    case "A":
      return "ace";
    case "J":
      return "jack";
    case "Q":
      return "queen";
    case "K":
      return "king";
    default:
      return rank;
  }
}

function getSuitName(suit) {
  switch (suit) {
    case "♠":
      return "spades";
    case "♥":
      return "hearts";
    case "♦":
      return "diamonds";
    case "♣":
      return "clubs";
    default:
      return "spades";
  }
}

function renderCards(container, cards) {
  container.innerHTML = "";
  cards.forEach((card, index) => {
    const cardEl = createCardElement(card);
    cardEl.style.animationDelay = `${index * 0.1}s`;
    container.appendChild(cardEl);
  });
}

function renderCardsWithAnimation(container, cards, animate = true) {
  container.innerHTML = "";
  cards.forEach((card, index) => {
    const cardEl = createCardElement(card);
    if (!animate) {
      cardEl.classList.add("no-animate");
    } else {
      cardEl.style.animationDelay = `${index * 0.1}s`;
    }
    container.appendChild(cardEl);
  });
}

function renderDealerCards(cards, animate, showHoleChanged = false) {
  dealerTimers.forEach((timer) => clearTimeout(timer));
  dealerTimers = [];
  if (!animate) {
    renderCardsWithAnimation(elements.dealerCards, cards, false);
    return;
  }

  const existingCards = elements.dealerCards.children.length;

  if (showHoleChanged && existingCards >= 2) {
    const hiddenEl = elements.dealerCards.children[1];
    const flipTimer = setTimeout(() => {
      const cardEl = createCardElement(cards[1]);
      cardEl.style.animationDelay = "0s";
      cardEl.classList.add("flip-in");
      hiddenEl.replaceWith(cardEl);
    }, 240);
    dealerTimers.push(flipTimer);
  }

  if (existingCards === 0) {
    elements.dealerCards.innerHTML = "";
    cards.forEach((card, index) => {
      const timer = setTimeout(() => {
        const cardEl = createCardElement(card);
        cardEl.style.animationDelay = "0s";
        elements.dealerCards.appendChild(cardEl);
      }, index * 1000);
      dealerTimers.push(timer);
    });
    return;
  }

  if (cards.length < existingCards) {
    elements.dealerCards.innerHTML = "";
    cards.forEach((card, index) => {
      const timer = setTimeout(() => {
        const cardEl = createCardElement(card);
        cardEl.style.animationDelay = "0s";
        elements.dealerCards.appendChild(cardEl);
      }, index * 1000);
      dealerTimers.push(timer);
    });
    return;
  }

  const startIndex = existingCards;
  for (let index = startIndex; index < cards.length; index += 1) {
    const timer = setTimeout(() => {
      const cardEl = createCardElement(cards[index]);
      cardEl.style.animationDelay = "0s";
      elements.dealerCards.appendChild(cardEl);
    }, (index - startIndex + 1) * 1000);
    dealerTimers.push(timer);
  }
}

function updateHandValue(element, value, status) {
  if (value === 0) {
    element.textContent = "";
    element.className = "hand-value";
    return;
  }

  element.textContent = value;
  element.className = "hand-value";

  if (status === "blackjack") {
    element.textContent = "21 - Blackjack!";
    element.classList.add("blackjack");
  } else if (status === "bust" || value > 21) {
    element.textContent = `${value} - Bust!`;
    element.classList.add("bust");
  } else if (status === "win" || status === "win_double") {
    element.classList.add("win");
  }
}

function updateControls() {
  const status = gameState.status;
  const currentPlayer = gameState.players[gameState.current_player_index];

  // Hide all control groups first
  elements.bettingControls.classList.add("hidden");
  elements.actionControls.classList.add("hidden");
  elements.roundOverControls.classList.add("hidden");

  if (status === "betting") {
    elements.bettingControls.classList.remove("hidden");
    updateBettingPlayerIndex();
  } else if (status === "playing") {
    elements.actionControls.classList.remove("hidden");

    const canActForCurrent =
      currentPlayer && hasTokenForPlayer(gameState.current_player_index);
    if (currentPlayer) {
      // Disable double if not first two cards or not enough chips
      const activeHand = currentPlayer.hands[currentPlayer.active_hand_index];
      const canDouble =
        isViewerTurn() &&
        canActForCurrent &&
        activeHand &&
        activeHand.cards.length === 2 &&
        activeHand.bet <= currentPlayer.chips;
      const canSplit =
        isViewerTurn() &&
        canActForCurrent &&
        activeHand &&
        activeHand.cards.length === 2 &&
        activeHand.cards[0].rank === activeHand.cards[1].rank &&
        activeHand.bet <= currentPlayer.chips &&
        !activeHand.is_split;

      elements.doubleBtn.disabled = !canDouble;
      elements.splitBtn.disabled = !canSplit;
    }

    const disableActions = !isViewerTurn() || !canActForCurrent;
    elements.hitBtn.disabled = disableActions;
    elements.standBtn.disabled = disableActions;
  } else if (status === "round_over" || status === "game_over") {
    elements.roundOverControls.classList.remove("hidden");

    if (status === "game_over") {
      elements.newRoundBtn.disabled = true;
    } else {
      elements.newRoundBtn.disabled = false;
    }
  }
}

function updateUI() {
  if (!gameState) return;

  const dealer = gameState.dealer;
  const dealerRenderKey = JSON.stringify(dealer.hand.cards);
  const showHoleChanged =
    dealer.show_hole_card && dealer.show_hole_card !== lastDealerShowHole;
  const shouldAnimateDealer =
    hasRenderedOnce &&
    (gameState.status === "dealer_turn" || gameState.status === "round_over") &&
    (dealerRenderKey !== lastDealerRenderKey || showHoleChanged);

  // Update cards
  if (dealerRenderKey !== lastDealerRenderKey || showHoleChanged) {
    renderDealerCards(dealer.hand.cards, shouldAnimateDealer, showHoleChanged);
    lastDealerRenderKey = dealerRenderKey;
    lastDealerShowHole = dealer.show_hole_card;
    lastDealerCards = dealer.hand.cards;
  }

  const playersRenderKey = JSON.stringify(gameState.players);
  if (playersRenderKey !== lastPlayersRenderKey) {
    renderPlayers(gameState.players, hasRenderedOnce);
    lastPlayersRenderKey = playersRenderKey;
  }

  // Update hand values
  updateHandValue(
    elements.dealerValue,
    dealer.hand.value,
    dealer.show_hole_card && dealer.hand.value > 21 ? "bust" : ""
  );

  // Update message
  showMessage(gameState.message, getMessageType(gameState));

  // Update controls
  updateControls();

  // Update count display
  elements.runningCount.textContent = gameState.running_count;

  // Update bet input max
  const activePlayer =
    gameState.players[getBetPlayerIndex()] || gameState.players[0];
  if (activePlayer) {
    elements.betInput.max = activePlayer.chips;
  }

  if (gameState.room_code) {
    elements.roomCodeDisplay.textContent = `Room: ${gameState.room_code}`;
    elements.roomCodeDisplay.classList.remove("hidden");
  } else {
    elements.roomCodeDisplay.classList.add("hidden");
  }

  if (!hasRenderedOnce) {
    hasRenderedOnce = true;
  }
}

function getMessageType(state) {
  const playerIndex = viewerIndex ?? 0;
  const player = state.players[playerIndex];
  const status = state.status;

  if (status === "round_over") {
    const handStatuses = player ? player.hands.map((hand) => hand.status) : [];
    if (
      handStatuses.some((s) => ["win", "win_double", "blackjack"].includes(s))
    ) {
      return "success";
    } else if (handStatuses.some((s) => ["lose", "bust"].includes(s))) {
      return "danger";
    } else if (handStatuses.some((s) => s === "push")) {
      return "warning";
    }
  }

  if (player && player.hands.some((hand) => hand.status === "bust")) {
    return "danger";
  }

  return "";
}

// Initialize
console.log("Blackjack Web initialized");

function getPlayerInputs() {
  return Array.from(document.querySelectorAll(".player-name-input"));
}

function getPlayerNames() {
  const names = getPlayerInputs()
    .map((input) => input.value.trim())
    .filter(Boolean);
  return names.length ? names.slice(0, 7) : ["Player 1"];
}

function refreshPlayerInputButtons() {
  const inputs = getPlayerInputs();
  inputs.forEach((input, index) => {
    const row = input.closest(".player-row");
    const removeBtn = row.querySelector(".remove-player-btn");
    removeBtn.disabled = inputs.length === 1;
    removeBtn.classList.toggle("hidden", inputs.length === 1);
  });
}

function addPlayerInput(defaultName) {
  const row = document.createElement("div");
  row.className = "player-row";
  row.innerHTML = `
    <input type="text" class="player-name-input" placeholder="Player name" value="${defaultName}">
    <button type="button" class="btn btn-secondary btn-small remove-player-btn">Remove</button>
  `;
  elements.playerList.appendChild(row);

  row.querySelector(".remove-player-btn").addEventListener("click", () => {
    row.remove();
    refreshPlayerInputButtons();
  });

  refreshPlayerInputButtons();
}

function renderPlayers(players, animateAll = true) {
  elements.playersContainer.innerHTML = "";

  players.forEach((player, index) => {
    const card = document.createElement("div");
    card.className = "player-card";
    if (index === gameState.current_player_index) {
      card.classList.add("active-player");
    }
    if (gameState.status === "betting" && index === bettingPlayerIndex) {
      card.classList.add("betting-player");
    }
    if (viewerIndex !== null && index === viewerIndex) {
      card.classList.add("viewer-player");
    }

    const header = document.createElement("div");
    header.innerHTML = `
      <h3>${player.name}</h3>
      <div class="player-meta">
        <span>💰 ${player.chips.toFixed(0)}</span>
      </div>
    `;
    card.appendChild(header);

    player.hands.forEach((hand, handIndex) => {
      const handEl = document.createElement("div");
      handEl.className = "player-hand";
      if (
        index === gameState.current_player_index &&
        handIndex === player.active_hand_index
      ) {
        handEl.classList.add("active-hand");
      }

      const headerEl = document.createElement("div");
      headerEl.className = "hand-header";
      headerEl.innerHTML = `
        <span>Hand ${handIndex + 1} • Bet $${hand.bet.toFixed(0)}</span>
        <span class="hand-value"></span>
      `;
      handEl.appendChild(headerEl);

      const cardsEl = document.createElement("div");
      cardsEl.className = "cards-container";
      const handKey = JSON.stringify(hand.cards);
      const handMapKey = `${index}-${handIndex}`;
      const shouldAnimate =
        animateAll && playerHandKeys.get(handMapKey) !== handKey;
      playerHandKeys.set(handMapKey, handKey);
      renderCardsWithAnimation(cardsEl, hand.cards, shouldAnimate);
      handEl.appendChild(cardsEl);

      const valueEl = headerEl.querySelector(".hand-value");
      updateHandValue(valueEl, hand.value, hand.status);

      card.appendChild(handEl);
    });

    elements.playersContainer.appendChild(card);
  });
}

function updateBettingPlayerIndex() {
  if (viewerIndex !== null) {
    bettingPlayerIndex = viewerIndex;
    return;
  }

  const firstAvailable = gameState.players.findIndex(
    (player, index) =>
      (player.hands[0]?.bet ?? 0) === 0 && hasTokenForPlayer(index)
  );
  if (firstAvailable >= 0) {
    bettingPlayerIndex = firstAvailable;
  }
}

function getBetPlayerIndex() {
  if (viewerIndex !== null) {
    return viewerIndex;
  }
  return bettingPlayerIndex;
}

function getActionPlayerIndex() {
  if (viewerIndex !== null) {
    return viewerIndex;
  }
  return gameState.current_player_index;
}

function isViewerTurn() {
  if (!gameState || gameState.status !== "playing") return false;
  if (viewerIndex === null) return true;
  return viewerIndex === gameState.current_player_index;
}

addPlayerInput("Player 1");

function getTokenForPlayer(playerIndex) {
  if (viewerToken) {
    return viewerToken;
  }
  if (localPlayerTokens && localPlayerTokens[playerIndex]) {
    return localPlayerTokens[playerIndex];
  }
  return null;
}

function hasTokenForPlayer(playerIndex) {
  return Boolean(getTokenForPlayer(playerIndex));
}

function startAutoRefresh() {
  if (watchActive) return;
  watchActive = true;
  watchLoop();
}

function stopAutoRefresh() {
  watchActive = false;
}

async function watchLoop() {
  while (watchActive) {
    const showCount = !elements.countDisplay.classList.contains("hidden");
    await refreshState(showCount);
    if (!watchActive) return;
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
}
