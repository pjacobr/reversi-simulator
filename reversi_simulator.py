#!/usr/bin/env python3

import sys
import time
from typing import Optional, Dict, List
from reversi import ReversiGame, Player
from ai_player import ReversiAI

class ReversiSimulator:
    def __init__(self):
        self.game = ReversiGame()
        self.ai = ReversiAI(depth=4, use_parallel=True)  # Optimized for speed
        self.user_player = Player.BLACK  # User's chosen side
        self.setup_mode = False
        
    def print_banner(self):
        """Print the welcome banner"""
        print("=" * 60)
        print("                REVERSI SIMULATOR")
        print("=" * 60)
        print("Welcome to the Reversi Simulator!")
        print("You can setup board positions and get AI move recommendations.")
        print("")
    
    def print_help(self):
        """Print help information"""
        print("\n" + "=" * 50)
        print("COMMANDS:")
        print("=" * 50)
        print("Game Control:")
        print("  show         - Display the current board")
        print("  reset        - Reset board to starting position")
        print("  clear        - Clear all pieces from board")
        print("  setup        - Enter setup mode to place pieces")
        print("  exit         - Quit the simulator")
        print("")
        print("Analysis:")
        print("  moves        - Show all possible moves for your team")
        print("  analyze      - Detailed analysis of all moves with scores")
        print("  best         - Show the AI's recommended best move")
        print("  team <color> - Set your team (black/white)")
        print("")
        print("Setup Mode (when in setup mode):")
        print("  place <pos> <color> - Place piece (e.g., 'place d3 black')")
        print("  done         - Exit setup mode")
        print("")
        print("Making Moves:")
        print("  <position>   - Make a move (e.g., 'd3', 'e4')")
        print("")
        print("Examples:")
        print("  show")
        print("  team black")
        print("  moves")
        print("  analyze")
        print("  d3")
        print("=" * 50 + "\n")
    
    def display_board(self):
        """Display the current board with additional information"""
        print("\n" + self.game.display_board())
        
        black_count, white_count = self.game.get_score()
        print(f"Score - Black (●): {black_count}, White (○): {white_count}")
        
        if self.user_player:
            user_color = "Black" if self.user_player == Player.BLACK else "White"
            print(f"Your team: {user_color}")
        
        if self.setup_mode:
            print("** SETUP MODE - Use 'place <pos> <color>' to add pieces **")
        print()
    
    def show_possible_moves(self):
        """Show all possible moves for the user's team"""
        if not self.user_player:
            print("Please set your team first using 'team <color>'")
            return
        
        valid_moves = self.game.get_valid_moves(self.user_player)
        
        if not valid_moves:
            print(f"No valid moves available for your team.")
            return
        
        print(f"\nPossible moves for your team:")
        positions = [self.game.coords_to_position(row, col) for row, col in valid_moves]
        print("  " + ", ".join(sorted(positions)))
        print()
    
    def analyze_moves(self):
        """Provide detailed analysis of all possible moves"""
        if not self.user_player:
            print("Please set your team first using 'team <color>'")
            return
        
        analysis = self.ai.get_move_analysis(self.game, self.user_player)
        
        if not analysis:
            print("No valid moves available for your team.")
            return
        
        print(f"\nDetailed Move Analysis:")
        print("=" * 70)
        
        # Time the analysis
        start_time = time.time()
        print(f"Analyzing {len(analysis)} moves...")
        
        print(f"{'Move':<6} {'Score':<8} {'Pieces':<7} {'Type':<10} {'Evaluation'}")
        print("-" * 70)
        
        # Sort moves by score (best first)
        sorted_moves = sorted(analysis.items(), key=lambda x: x[1]['score'], reverse=True)
        
        for position, data in sorted_moves:
            score = data['score']
            pieces = data['pieces_gained']
            pos_type = data['position_type']
            
            # Evaluation description
            if score > 50:
                evaluation = "Excellent"
            elif score > 20:
                evaluation = "Very Good"
            elif score > 0:
                evaluation = "Good"
            elif score > -20:
                evaluation = "Okay"
            elif score > -50:
                evaluation = "Poor"
            else:
                evaluation = "Very Poor"
            
            print(f"{position:<6} {score:>7.1f} {pieces:>6} {pos_type:<10} {evaluation}")
        
        print("-" * 70)
        
        analysis_time = time.time() - start_time
        best_move = sorted_moves[0]
        print(f"Recommendation: {best_move[0]} (Score: {best_move[1]['score']:.1f})")
        print(f"Analysis completed in {analysis_time:.2f} seconds ({len(analysis)} moves)")
        print()
    
    def get_best_move(self):
        """Show the AI's recommended best move"""
        if not self.user_player:
            print("Please set your team first using 'team <color>'")
            return
        
        valid_moves = self.game.get_valid_moves(self.user_player)
        if not valid_moves:
            print("No valid moves available for your team.")
            return
        
        start_time = time.time()
        best_move = self.ai.get_best_move(self.game, self.user_player)
        analysis_time = time.time() - start_time
        
        if best_move:
            position = self.game.coords_to_position(best_move[0], best_move[1])
            
            # Get the score for this move
            analysis = self.ai.get_move_analysis(self.game, self.user_player)
            score = analysis[position]['score']
            pieces = analysis[position]['pieces_gained']
            pos_type = analysis[position]['position_type']
            
            print(f"\nAI Recommendation:")
            print(f"  Best move: {position}")
            print(f"  Score: {score:.1f}")
            print(f"  Pieces gained: {pieces}")
            print(f"  Position type: {pos_type}")
            print(f"  Analysis time: {analysis_time:.2f} seconds")
            print()
    
    def set_team(self, team_str: str):
        """Set the user's team"""
        team_str = team_str.lower().strip()
        if team_str in ['black', 'b', '●']:
            self.user_player = Player.BLACK
            print("Team set to Black (●)")
        elif team_str in ['white', 'w', '○']:
            self.user_player = Player.WHITE
            print("Team set to White (○)")
        else:
            print("Invalid team. Use 'black' or 'white'")
    
    def enter_setup_mode(self):
        """Enter setup mode for manual board configuration"""
        self.setup_mode = True
        print("Entering setup mode. Commands:")
        print("  place <position> <color> - Place a piece (e.g., 'place d3 black')")
        print("  done - Exit setup mode")
    
    def place_piece_setup(self, position: str, color: str):
        """Place a piece in setup mode"""
        try:
            row, col = self.game.position_to_coords(position)
            
            color = color.lower().strip()
            if color in ['black', 'b', '●']:
                player = Player.BLACK
            elif color in ['white', 'w', '○']:
                player = Player.WHITE
            elif color in ['empty', 'e', '.', 'none']:
                player = Player.EMPTY
            else:
                print("Invalid color. Use 'black', 'white', or 'empty'")
                return
            
            self.game.place_piece(row, col, player)
            piece_name = "Black" if player == Player.BLACK else "White" if player == Player.WHITE else "Empty"
            print(f"Placed {piece_name} piece at {position}")
            
        except ValueError as e:
            print(f"Error: {e}")
    
    def make_move(self, position: str):
        """Make a move on the board"""
        if self.setup_mode:
            print("You're in setup mode. Use 'place <pos> <color>' or 'done' to exit.")
            return
        
        if not self.user_player:
            print("Please set your team first using 'team <color>'")
            return
        
        try:
            row, col = self.game.position_to_coords(position)
            
            if self.game.make_move(row, col, self.user_player):
                print(f"Move made: {position}")
                self.display_board()
            else:
                print(f"Invalid move: {position}")
                print("Use 'moves' to see available moves.")
                
        except ValueError as e:
            print(f"Error: {e}")
    
    def process_command(self, command: str):
        """Process a user command"""
        parts = command.strip().split()
        if not parts:
            return True
        
        cmd = parts[0].lower()
        
        if cmd in ['quit', 'exit', 'q']:
            return False
        elif cmd in ['help', 'h', '?']:
            self.print_help()
        elif cmd == 'show':
            self.display_board()
        elif cmd == 'reset':
            self.game.reset_board()
            self.setup_mode = False
            print("Board reset to starting position.")
        elif cmd == 'clear':
            self.game.clear_board()
            self.setup_mode = False
            print("Board cleared.")
        elif cmd == 'setup':
            self.enter_setup_mode()
        elif cmd == 'done' and self.setup_mode:
            self.setup_mode = False
            print("Exited setup mode.")
        elif cmd == 'moves':
            self.show_possible_moves()
        elif cmd == 'analyze':
            self.analyze_moves()
        elif cmd == 'best':
            self.get_best_move()
        elif cmd == 'team' and len(parts) > 1:
            self.set_team(parts[1])
        elif cmd == 'place' and self.setup_mode and len(parts) >= 3:
            self.place_piece_setup(parts[1], parts[2])
        elif len(cmd) == 2 and cmd[0] in 'abcdefgh' and cmd[1] in '12345678':
            # This is a move position
            self.make_move(cmd)
        else:
            if self.setup_mode and cmd == 'place':
                print("Usage: place <position> <color>")
                print("Example: place d3 black")
            elif cmd == 'team':
                print("Usage: team <color>")
                print("Example: team black")
            else:
                print(f"Unknown command: {command}")
                print("Type 'help' for available commands.")
        
        return True
    
    def run(self):
        """Main simulator loop"""
        self.print_banner()
        self.print_help()
        
        print("Starting with a fresh board. Type 'help' for commands.\n")
        self.display_board()
        
        while True:
            try:
                if self.setup_mode:
                    prompt = "Setup> "
                else:
                    prompt = "Reversi> "
                
                command = input(prompt).strip()
                
                if not self.process_command(command):
                    break
                    
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except EOFError:
                print("\nGoodbye!")
                break

if __name__ == "__main__":
    simulator = ReversiSimulator()
    simulator.run()