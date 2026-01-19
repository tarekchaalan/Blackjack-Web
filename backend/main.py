# Tarek Chaalan
# FastAPI backend for web blackjack

"""
REST API for the blackjack game.
"""

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Dict
import asyncio
import random
import string
import os

from .models import (
    NewGameRequest, BetRequest, ActionRequest, GameStateResponse, JoinRoomRequest
)
from .game_engine import BlackjackGame

app = FastAPI(
    title="Blackjack API",
    description="A web-based blackjack game API",
    version="1.0.0"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory game storage (use Redis for production)
games: Dict[str, BlackjackGame] = {}
rooms: Dict[str, str] = {}


def generate_room_code(length: int = 5) -> str:
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choice(alphabet) for _ in range(length))
        if code not in rooms:
            return code


@app.post("/api/game/new", response_model=GameStateResponse)
async def create_game(request: NewGameRequest):
    """Create a new blackjack game."""
    if not request.player_names:
        raise HTTPException(status_code=400, detail="At least one player required")

    if len(request.player_names) > 7:
        raise HTTPException(status_code=400, detail="Maximum 7 players allowed")

    room_code = generate_room_code()
    game = BlackjackGame(request.player_names, room_code=room_code)
    games[game.game_id] = game
    rooms[room_code] = game.game_id

    return game.get_state(viewer_index=None, include_local_tokens=True)


@app.get("/api/game/{game_id}", response_model=GameStateResponse)
async def get_game(game_id: str, show_count: bool = False):
    """Get the current state of a game."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    return games[game_id].get_state(show_count=show_count)


@app.get("/api/game/{game_id}/watch", response_model=GameStateResponse)
async def watch_game(game_id: str, since: float = 0.0, timeout: float = 25.0, show_count: bool = False):
    """Long-poll for game updates."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    game = games[game_id]
    if game.updated_at > since:
        return game.get_state(show_count=show_count)

    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < timeout:
        await asyncio.sleep(0.5)
        if game.updated_at > since:
            return game.get_state(show_count=show_count)

    return Response(status_code=204)


@app.post("/api/game/{game_id}/bet", response_model=GameStateResponse)
async def place_bet(game_id: str, request: BetRequest):
    """Place a bet for a player."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    game = games[game_id]
    success = game.place_bet(request.player_index, request.amount, request.player_token)

    if not success:
        raise HTTPException(status_code=400, detail=game.message)

    return game.get_state()


@app.post("/api/game/{game_id}/action", response_model=GameStateResponse)
async def player_action(game_id: str, request: ActionRequest):
    """Execute a player action (hit, stand, double)."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    game = games[game_id]
    success = game.player_action(request.player_index, request.action, request.player_token)

    if not success:
        raise HTTPException(status_code=400, detail=game.message)

    return game.get_state()


@app.post("/api/game/{game_id}/new-round", response_model=GameStateResponse)
async def new_round(game_id: str):
    """Start a new round in the current game."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    game = games[game_id]
    success = game.new_round()

    if not success:
        raise HTTPException(status_code=400, detail=game.message)

    return game.get_state()


@app.delete("/api/game/{game_id}")
async def delete_game(game_id: str):
    """Delete a game session."""
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    room_codes = [code for code, gid in rooms.items() if gid == game_id]
    for code in room_codes:
        del rooms[code]
    del games[game_id]
    return {"message": "Game deleted"}


@app.post("/api/room/join", response_model=GameStateResponse)
async def join_room(request: JoinRoomRequest):
    """Join a game using a room code."""
    room_code = request.room_code.strip().upper()
    if room_code not in rooms:
        raise HTTPException(status_code=404, detail="Room not found")

    game_id = rooms[room_code]
    game = games[game_id]
    success, player_index, player_token = game.add_player(request.player_name)

    if not success:
        raise HTTPException(status_code=400, detail=game.message)

    return game.get_state(viewer_index=player_index, viewer_token=player_token)


# Serve static files (frontend)
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=os.path.join(frontend_path, "static")), name="static")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(frontend_path, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
