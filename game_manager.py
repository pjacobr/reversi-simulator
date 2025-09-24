#!/usr/bin/env python3

import os
import json
import glob
from datetime import datetime
from typing import List, Dict, Optional

class GameManager:
    """Utility class for managing saved game files"""
    
    def __init__(self, save_directory: str = "saved_games"):
        self.save_directory = save_directory
        self.ensure_save_directory()
    
    def ensure_save_directory(self):
        """Ensure the saved games directory exists"""
        os.makedirs(self.save_directory, exist_ok=True)
    
    def generate_filename(self, prefix: str = "game", extension: str = ".json") -> str:
        """Generate a unique filename with timestamp"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}{extension}"
    
    def list_saved_games(self) -> List[Dict]:
        """List all saved games with metadata"""
        games = []
        pattern = os.path.join(self.save_directory, "*.json")
        
        for filepath in glob.glob(pattern):
            try:
                with open(filepath, 'r') as f:
                    game_data = json.load(f)
                
                filename = os.path.basename(filepath)
                file_stats = os.stat(filepath)
                
                game_info = {
                    "filename": filename,
                    "name": filename.replace('.json', ''),
                    "timestamp": game_data.get("timestamp", "Unknown"),
                    "score": game_data.get("score", {"black": 0, "white": 0}),
                    "current_player": game_data.get("current_player", "Unknown"),
                    "game_over": game_data.get("game_over", False),
                    "winner": game_data.get("winner"),
                    "file_size": file_stats.st_size,
                    "modified_time": datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                    "version": game_data.get("version", "Unknown"),
                    "metadata": game_data.get("metadata", {})
                }
                
                games.append(game_info)
                
            except (json.JSONDecodeError, IOError, KeyError):
                # Skip invalid files
                continue
        
        # Sort by timestamp (newest first)
        games.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return games
    
    def delete_saved_game(self, filename: str) -> bool:
        """Delete a saved game file"""
        try:
            if not filename.endswith('.json'):
                filename += '.json'
            
            filepath = os.path.join(self.save_directory, filename)
            
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
            
            return False
            
        except (IOError, OSError):
            return False
    
    def get_game_info(self, filename: str) -> Optional[Dict]:
        """Get detailed information about a specific saved game"""
        try:
            if not filename.endswith('.json'):
                filename += '.json'
            
            filepath = os.path.join(self.save_directory, filename)
            
            if not os.path.exists(filepath):
                return None
            
            with open(filepath, 'r') as f:
                game_data = json.load(f)
            
            file_stats = os.stat(filepath)
            
            return {
                "filename": filename,
                "name": filename.replace('.json', ''),
                "filepath": filepath,
                "game_data": game_data,
                "file_size": file_stats.st_size,
                "created_time": datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                "modified_time": datetime.fromtimestamp(file_stats.st_mtime).isoformat()
            }
            
        except (json.JSONDecodeError, IOError, OSError):
            return None
    
    def validate_game_file(self, filename: str) -> bool:
        """Validate that a saved game file is properly formatted"""
        try:
            if not filename.endswith('.json'):
                filename += '.json'
            
            filepath = os.path.join(self.save_directory, filename)
            
            if not os.path.exists(filepath):
                return False
            
            with open(filepath, 'r') as f:
                game_data = json.load(f)
            
            # Check required fields
            required_fields = ["board", "current_player"]
            for field in required_fields:
                if field not in game_data:
                    return False
            
            # Validate board structure
            board = game_data["board"]
            if len(board) != 8 or any(len(row) != 8 for row in board):
                return False
            
            # Validate pieces
            valid_pieces = {"black", "white", "empty"}
            for row in board:
                for piece in row:
                    if piece.lower() not in valid_pieces:
                        return False
            
            # Validate current player
            if game_data["current_player"].lower() not in {"black", "white"}:
                return False
            
            return True
            
        except (json.JSONDecodeError, IOError, OSError, KeyError, AttributeError):
            return False
    
    def cleanup_old_games(self, max_games: int = 50) -> int:
        """Remove oldest saved games, keeping only max_games newest"""
        games = self.list_saved_games()
        
        if len(games) <= max_games:
            return 0
        
        # Sort by timestamp and remove oldest
        games_to_delete = games[max_games:]
        deleted_count = 0
        
        for game in games_to_delete:
            if self.delete_saved_game(game["filename"]):
                deleted_count += 1
        
        return deleted_count
    
    def get_save_directory_stats(self) -> Dict:
        """Get statistics about the saved games directory"""
        games = self.list_saved_games()
        
        if not games:
            return {
                "total_games": 0,
                "total_size": 0,
                "directory_path": os.path.abspath(self.save_directory)
            }
        
        total_size = sum(game["file_size"] for game in games)
        
        return {
            "total_games": len(games),
            "total_size": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "directory_path": os.path.abspath(self.save_directory),
            "oldest_game": games[-1]["timestamp"] if games else None,
            "newest_game": games[0]["timestamp"] if games else None
        }