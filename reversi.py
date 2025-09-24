import copy
import json
import os
from datetime import datetime
from typing import List, Tuple, Optional, Dict
from enum import Enum

class Player(Enum):
    BLACK = 1
    WHITE = -1
    EMPTY = 0

class ReversiGame:
    def __init__(self):
        self.board = [[Player.EMPTY for _ in range(8)] for _ in range(8)]
        self.current_player = Player.BLACK
        self.reset_board()
    
    def reset_board(self):
        """Reset the board to starting position"""
        # Clear board
        for i in range(8):
            for j in range(8):
                self.board[i][j] = Player.EMPTY
        
        # Set up starting position
        self.board[3][3] = Player.WHITE
        self.board[3][4] = Player.BLACK
        self.board[4][3] = Player.BLACK
        self.board[4][4] = Player.WHITE
        
        self.current_player = Player.BLACK
    
    def clear_board(self):
        """Clear all pieces from the board"""
        for i in range(8):
            for j in range(8):
                self.board[i][j] = Player.EMPTY
    
    def place_piece(self, row: int, col: int, player: Player) -> bool:
        """Manually place a piece on the board (for setup mode)"""
        if 0 <= row < 8 and 0 <= col < 8:
            self.board[row][col] = player
            return True
        return False
    
    def is_valid_position(self, row: int, col: int) -> bool:
        """Check if position is within board bounds"""
        return 0 <= row < 8 and 0 <= col < 8
    
    def is_valid_move(self, row: int, col: int, player: Player) -> bool:
        """Check if a move is valid for the given player"""
        if not self.is_valid_position(row, col):
            return False
        
        if self.board[row][col] != Player.EMPTY:
            return False
        
        # Check all 8 directions
        directions = [(-1, -1), (-1, 0), (-1, 1),
                     (0, -1),           (0, 1),
                     (1, -1),  (1, 0),  (1, 1)]
        
        for dr, dc in directions:
            if self._would_flip_in_direction(row, col, dr, dc, player):
                return True
        
        return False
    
    def _would_flip_in_direction(self, row: int, col: int, dr: int, dc: int, player: Player) -> bool:
        """Check if placing a piece would flip any pieces in a given direction"""
        r, c = row + dr, col + dc
        found_opponent = False
        
        while self.is_valid_position(r, c):
            if self.board[r][c] == Player.EMPTY:
                return False
            elif self.board[r][c] == player:
                return found_opponent
            else:  # opponent piece
                found_opponent = True
            r += dr
            c += dc
        
        return False
    
    def make_move(self, row: int, col: int, player: Player) -> bool:
        """Make a move and flip appropriate pieces"""
        if not self.is_valid_move(row, col, player):
            return False
        
        self.board[row][col] = player
        
        # Flip pieces in all valid directions
        directions = [(-1, -1), (-1, 0), (-1, 1),
                     (0, -1),           (0, 1),
                     (1, -1),  (1, 0),  (1, 1)]
        
        for dr, dc in directions:
            if self._would_flip_in_direction(row, col, dr, dc, player):
                self._flip_in_direction(row, col, dr, dc, player)
        
        return True
    
    def _flip_in_direction(self, row: int, col: int, dr: int, dc: int, player: Player):
        """Flip pieces in a given direction"""
        r, c = row + dr, col + dc
        
        while self.is_valid_position(r, c) and self.board[r][c] != player:
            self.board[r][c] = player
            r += dr
            c += dc
    
    def get_valid_moves(self, player: Player) -> List[Tuple[int, int]]:
        """Get all valid moves for a player"""
        valid_moves = []
        for row in range(8):
            for col in range(8):
                if self.is_valid_move(row, col, player):
                    valid_moves.append((row, col))
        return valid_moves
    
    def has_valid_moves(self, player: Player) -> bool:
        """Check if player has any valid moves"""
        return len(self.get_valid_moves(player)) > 0
    
    def get_score(self) -> Tuple[int, int]:
        """Get current score (black_count, white_count)"""
        black_count = 0
        white_count = 0
        
        for row in range(8):
            for col in range(8):
                if self.board[row][col] == Player.BLACK:
                    black_count += 1
                elif self.board[row][col] == Player.WHITE:
                    white_count += 1
        
        return black_count, white_count
    
    def is_game_over(self) -> bool:
        """Check if the game is over"""
        return not self.has_valid_moves(Player.BLACK) and not self.has_valid_moves(Player.WHITE)
    
    def get_winner(self) -> Optional[Player]:
        """Get the winner of the game"""
        if not self.is_game_over():
            return None
        
        black_count, white_count = self.get_score()
        if black_count > white_count:
            return Player.BLACK
        elif white_count > black_count:
            return Player.WHITE
        else:
            return None  # Tie
    
    def copy(self) -> 'ReversiGame':
        """Create a deep copy of the game state"""
        new_game = ReversiGame()
        new_game.board = copy.deepcopy(self.board)
        new_game.current_player = self.current_player
        return new_game
    
    def display_board(self) -> str:
        """Return a string representation of the board"""
        result = "  a b c d e f g h\n"
        for i in range(8):
            result += f"{i+1} "
            for j in range(8):
                if self.board[i][j] == Player.BLACK:
                    result += "● "
                elif self.board[i][j] == Player.WHITE:
                    result += "○ "
                else:
                    result += ". "
            result += f"{i+1}\n"
        result += "  a b c d e f g h\n"
        return result
    
    def position_to_coords(self, position: str) -> Tuple[int, int]:
        """Convert position like 'a1' to (row, col) coordinates"""
        if len(position) != 2:
            raise ValueError("Position must be two characters (e.g., 'a1')")
        
        col = ord(position[0].lower()) - ord('a')
        row = int(position[1]) - 1
        
        if not (0 <= row < 8 and 0 <= col < 8):
            raise ValueError("Position out of bounds")
        
        return row, col
    
    def coords_to_position(self, row: int, col: int) -> str:
        """Convert (row, col) coordinates to position like 'a1'"""
        return chr(ord('a') + col) + str(row + 1)
    
    def to_dict(self, metadata: Optional[Dict] = None) -> Dict:
        """Convert game state to dictionary for JSON serialization"""
        # Convert board to serializable format
        board_data = []
        for row in range(8):
            row_data = []
            for col in range(8):
                if self.board[row][col] == Player.BLACK:
                    row_data.append("black")
                elif self.board[row][col] == Player.WHITE:
                    row_data.append("white")
                else:
                    row_data.append("empty")
            board_data.append(row_data)
        
        # Get current score
        black_count, white_count = self.get_score()
        
        game_data = {
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),
            "board": board_data,
            "current_player": "black" if self.current_player == Player.BLACK else "white",
            "score": {
                "black": black_count,
                "white": white_count
            },
            "game_over": self.is_game_over(),
            "winner": None
        }
        
        # Add winner if game is over
        if self.is_game_over():
            winner = self.get_winner()
            if winner == Player.BLACK:
                game_data["winner"] = "black"
            elif winner == Player.WHITE:
                game_data["winner"] = "white"
            else:
                game_data["winner"] = "tie"
        
        # Add any additional metadata
        if metadata:
            game_data["metadata"] = metadata
        
        return game_data
    
    def from_dict(self, data: Dict) -> bool:
        """Load game state from dictionary (from JSON)"""
        try:
            # Validate required fields
            if "board" not in data or "current_player" not in data:
                return False
            
            # Clear current board
            self.clear_board()
            
            # Load board state
            board_data = data["board"]
            if len(board_data) != 8 or any(len(row) != 8 for row in board_data):
                return False
            
            for row in range(8):
                for col in range(8):
                    piece = board_data[row][col].lower()
                    if piece == "black":
                        self.board[row][col] = Player.BLACK
                    elif piece == "white":
                        self.board[row][col] = Player.WHITE
                    elif piece == "empty":
                        self.board[row][col] = Player.EMPTY
                    else:
                        return False
            
            # Set current player
            current_player = data["current_player"].lower()
            if current_player == "black":
                self.current_player = Player.BLACK
            elif current_player == "white":
                self.current_player = Player.WHITE
            else:
                return False
            
            return True
            
        except (KeyError, ValueError, TypeError):
            return False
    
    def save_to_file(self, filename: str, metadata: Optional[Dict] = None) -> bool:
        """Save game state to a JSON file"""
        try:
            # Ensure the saved_games directory exists
            save_dir = "saved_games"
            os.makedirs(save_dir, exist_ok=True)
            
            # Generate full file path
            if not filename.endswith('.json'):
                filename += '.json'
            filepath = os.path.join(save_dir, filename)
            
            # Save game data
            game_data = self.to_dict(metadata)
            with open(filepath, 'w') as f:
                json.dump(game_data, f, indent=2)
            
            return True
            
        except (IOError, OSError):
            return False
    
    def load_from_file(self, filename: str) -> bool:
        """Load game state from a JSON file"""
        try:
            # Generate full file path
            save_dir = "saved_games"
            if not filename.endswith('.json'):
                filename += '.json'
            filepath = os.path.join(save_dir, filename)
            
            # Check if file exists
            if not os.path.exists(filepath):
                return False
            
            # Load game data
            with open(filepath, 'r') as f:
                game_data = json.load(f)
            
            return self.from_dict(game_data)
            
        except (IOError, OSError, json.JSONDecodeError):
            return False
