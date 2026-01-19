# Blackjack Web

A web-based version of the terminal Blackjack game by Tarek Chaalan.

## Features

- 🎰 Full blackjack gameplay (Hit, Stand, Double, Split)
- 👥 Local multi-player support (up to 7 players)
- 🔗 Join by room code (shared game sessions)
- 💰 Chip-based betting system
- 🃏 Card UI with animations
- 📊 Optional card counting display (press 'C' to toggle)
- ⌨️ Keyboard shortcuts (H/S/D for actions)
- 📱 Mobile responsive design

## Project Structure

```
Blackjack-Web/
├── backend/
│   ├── main.py           # FastAPI application
│   ├── game_engine.py    # Core game logic
│   ├── models.py         # Pydantic data models
│   ├── card.py           # Card value calculations
│   ├── deck.py           # Deck management
│   └── requirements.txt  # Python dependencies
├── frontend/
│   ├── index.html        # Main HTML page
│   └── static/
│       ├── styles.css    # Styling
│       └── app.js        # Frontend JavaScript
└── README.md
```

## Quick Start

### 1. Install Dependencies

```bash
cd Blackjack-Web/backend
pip install -r requirements.txt
```

### 2. Run the Server

```bash
# From the Blackjack-Web directory
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Open in Browser

Navigate to [http://localhost:8000](http://localhost:8000)

## API Endpoints

| Method | Endpoint                   | Description                            |
| ------ | -------------------------- | -------------------------------------- |
| POST   | `/api/game/new`            | Create a new game                      |
| GET    | `/api/game/{id}`           | Get game state                         |
| GET    | `/api/game/{id}/watch`     | Long-poll for game updates             |
| POST   | `/api/game/{id}/bet`       | Place a bet                            |
| POST   | `/api/game/{id}/action`    | Player action (hit/stand/double/split) |
| POST   | `/api/game/{id}/new-round` | Start new round                        |
| DELETE | `/api/game/{id}`           | Delete game                            |
| POST   | `/api/room/join`           | Join a game by room code               |

## Keyboard Shortcuts

| Key | Action               |
| --- | -------------------- |
| H   | Hit                  |
| S   | Stand                |
| D   | Double               |
| C   | Toggle count display |

## Development

### Running in Development Mode

```bash
uvicorn backend.main:app --reload
```

The `--reload` flag enables hot-reloading for development.

### API Documentation

FastAPI provides automatic API documentation:

- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Deployment

### Cloud Platforms

This app can be deployed to:

- **Railway** - Connect repo, set start command
- **Render** - Web service with Python environment
- **Fly.io** - Use Dockerfile deployment
- **DigitalOcean App Platform** - Python web service

## Future Enhancements (Roadmap)

- [ ] Multiplayer support (WebSockets)
- [ ] Persistent player data (database)
- [ ] Split hand support
- [ ] Insurance betting
- [ ] Game statistics
- [ ] Leaderboards

## License

MIT License - See the main project for details.
