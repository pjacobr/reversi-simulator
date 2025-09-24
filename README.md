# Reversi Simulator

A comprehensive Reversi (Othello) game simulator with AI move analysis and board setup capabilities. Available in both **Web UI** and **CLI** versions.

## Features

- **🌐 Interactive Web UI** with visual board, drag-and-drop, and real-time analysis
- **💻 Command-line interface** for terminal-based gameplay
- **🤖 AI opponent** with minimax algorithm and alpha-beta pruning
- **⚙️ Board setup mode** to create custom positions
- **📊 Move analysis** with detailed scoring for each possible move
- **🎯 Position evaluation** considering material, position value, mobility, corners, and edges
- **⚫⚪ Team selection** - play as either Black or White
- **⭐ Move recommendations** from the AI

## Quick Start

### 🌐 Web UI (Recommended)

```bash
# Run the web interface
./run_web.sh

# Then open your browser to http://127.0.0.1:5000
```

### 💻 Command Line Interface

```bash
# Run the CLI simulator
python3 reversi_simulator.py

# Or make it executable and run directly
chmod +x reversi_simulator.py
./reversi_simulator.py
```

## Usage Examples

### 🌐 Web UI Usage

The web interface provides an intuitive point-and-click experience:

1. **Choose Your Team**: Click on Black or White team buttons
2. **Make Moves**: Click on highlighted valid move squares
3. **Setup Mode**: Click "Setup" button, then click board squares to place pieces
4. **AI Analysis**: 
   - "Show Moves" - highlights all valid moves
   - "Best Move" - shows AI's top recommendation with golden highlight
   - "Analyze All" - detailed scoring panel for all moves
5. **Board Controls**: Reset to starting position or clear board entirely

### 💻 CLI Commands

```
Reversi> show                    # Display current board
Reversi> team black              # Set your team to Black
Reversi> moves                   # Show all possible moves
Reversi> analyze                 # Get detailed move analysis
Reversi> best                    # Get AI's best move recommendation
Reversi> d3                      # Make a move at position d3
```

### Setup Mode

```
Reversi> clear                   # Clear the board
Reversi> setup                   # Enter setup mode
Setup> place d4 black            # Place black piece at d4
Setup> place e4 white            # Place white piece at e4
Setup> done                      # Exit setup mode
```

### Analysis Output

When you use the `analyze` command, you'll see detailed information about each move:

```
Move   Score   Pieces Type       Evaluation
------------------------------------------------------
d6      45.2       3  Edge       Very Good
c5      23.1       2  Near Edge  Very Good
f4       8.7       1  Interior   Good
e6      -2.3       1  Edge       Okay
------------------------------------------------------
Recommendation: d6 (Score: 45.2)
```

## Command Reference

### Game Control
- `show` - Display the current board with score
- `reset` - Reset board to starting position
- `clear` - Clear all pieces from board
- `setup` - Enter setup mode to manually place pieces
- `exit` / `quit` - Quit the simulator
- `help` - Show help information

### Analysis
- `moves` - Show all possible moves for your team
- `analyze` - Detailed analysis of all moves with scores
- `best` - Show the AI's recommended best move
- `team <color>` - Set your team (black/white)

### Setup Mode Commands
- `place <position> <color>` - Place a piece (e.g., `place d3 black`)
- `done` - Exit setup mode

### Making Moves
- `<position>` - Make a move at the specified position (e.g., `d3`, `e4`)

## Position Notation

Positions are specified using standard chess notation:
- Columns: a-h (left to right)
- Rows: 1-8 (top to bottom)
- Examples: `a1`, `d4`, `h8`

## AI Features

The AI uses several evaluation criteria:

1. **Material Count** - Number of pieces on the board
2. **Position Values** - Corners are most valuable, edges less so
3. **Mobility** - Number of legal moves available
4. **Corner Control** - Securing corners provides stability
5. **Edge Stability** - Control of board edges

The AI adapts its strategy based on game phase:
- **Early Game**: Focuses on position and mobility
- **Late Game**: Prioritizes material advantage and corners

## File Structure

```
reversi-sim/
├── reversi.py              # Core game logic
├── ai_player.py            # AI implementation with minimax
├── app.py                  # Flask web server
├── templates/
│   └── index.html          # Web UI frontend
├── reversi_simulator.py    # Interactive CLI interface
├── run_web.sh             # Web UI startup script
└── README.md              # This documentation
```

## Technical Details

- **Language**: Python 3
- **Algorithm**: Minimax with alpha-beta pruning
- **Search Depth**: 4 levels (configurable)
- **Board Size**: 8x8 standard Reversi board
- **Move Validation**: Full rule compliance including piece flipping

## Tips for Using the Simulator

1. **Start with the starting position**: Use `reset` to get the standard Reversi starting setup
2. **Choose your team**: Use `team black` or `team white` to set which side you're analyzing
3. **Analyze before moving**: Use `analyze` to see all possible moves and their evaluations
4. **Experiment with positions**: Use setup mode to test specific board configurations
5. **Understand the scoring**: Positive scores favor your team, negative scores favor the opponent

## Example Session

```bash
$ python3 reversi_simulator.py

============================================================
                    REVERSI SIMULATOR
============================================================
Welcome to the Reversi Simulator!
You can setup board positions and get AI move recommendations.

  a b c d e f g h
1 . . . . . . . . 1
2 . . . . . . . . 2
3 . . . . . . . . 3
4 . . . ○ ● . . . 4
5 . . . ● ○ . . . 5
6 . . . . . . . . 6
7 . . . . . . . . 7
8 . . . . . . . . 8
  a b c d e f g h

Score - Black (●): 2, White (○): 2
Your team: Black

Reversi> moves
Possible moves for your team:
  c4, d3, e6, f5

Reversi> analyze
Detailed Move Analysis:
======================================================================
Move   Score   Pieces Type       Evaluation
----------------------------------------------------------------------
f5      12.3       2  Interior    Good
e6       8.7       2  Edge        Good
d3       5.2       2  Interior    Good
c4       2.1       2  Interior    Good
----------------------------------------------------------------------
Recommendation: f5 (Score: 12.3)

Reversi> f5
Move made: f5
```

This simulator provides everything you need to analyze Reversi positions and improve your gameplay!