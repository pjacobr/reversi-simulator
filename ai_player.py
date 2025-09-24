from typing import Tuple, Dict, Optional
from reversi import ReversiGame, Player
import math
import concurrent.futures
import threading
from functools import partial

class ReversiAI:
    def __init__(self, depth: int = 4, use_parallel: bool = True, max_workers: int = None):
        self.depth = depth
        self.use_parallel = use_parallel
        self.max_workers = max_workers or min(6, (threading.active_count() + 4))  # Conservative thread count
        self.adaptive_depth = True  # Enable adaptive depth scaling
        self.max_analysis_time = 10.0  # Maximum time to spend on analysis (seconds)
        
        # Performance optimizations
        self._position_cache = {}  # Cache for position evaluations
        self._stability_cache = {}  # Cache for stability calculations
        self._mobility_cache = {}  # Cache for mobility calculations
        
        # Base position value matrix (will be modified dynamically)
        self.base_position_weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ]
        
        # Corner and adjacent square definitions
        self.corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        self.x_squares = [(1, 1), (1, 6), (6, 1), (6, 6)]  # Diagonal to corners
        self.c_squares = [(0, 1), (1, 0), (0, 6), (1, 7), (6, 0), (7, 1), (6, 7), (7, 6)]  # Adjacent to corners
        
        # Direction vectors for stability analysis
        self.directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    
    def clear_caches(self):
        """Clear all performance caches"""
        self._position_cache.clear()
        self._stability_cache.clear()
        self._mobility_cache.clear()
    
    def get_adaptive_depth(self, num_moves: int) -> int:
        """Calculate search depth based on number of moves to analyze"""
        if not self.adaptive_depth:
            return self.depth
        
        # Scale depth down as branching factor increases
        if num_moves <= 4:
            return self.depth  # Full depth for simple positions
        elif num_moves <= 8:
            return max(3, self.depth - 1)  # Reduce by 1
        elif num_moves <= 12:
            return max(2, self.depth - 2)  # Reduce by 2 for complex positions
        else:
            return 2  # Minimum depth for very complex positions
    
    def evaluate_position(self, game: ReversiGame, player: Player, search_depth: int = None) -> float:
        """
        Sophisticated evaluation function using multiple strategic factors.
        Positive values favor the player, negative values favor the opponent.
        Optimizes evaluation based on search depth for performance.
        """
        if game.is_game_over():
            winner = game.get_winner()
            if winner == player:
                return 10000  # Win
            elif winner is None:
                return 0  # Tie
            else:
                return -10000  # Loss
        
        opponent = Player.WHITE if player == Player.BLACK else Player.BLACK
        black_count, white_count = game.get_score()
        total_pieces = black_count + white_count
        game_phase = total_pieces / 64.0  # 0 = early game, 1 = end game
        
        # 1. Material advantage (piece count difference)
        if player == Player.BLACK:
            material_score = black_count - white_count
        else:
            material_score = white_count - black_count
        
        # Use fast evaluation for deep searches, full evaluation for shallow
        is_deep_search = search_depth is not None and search_depth <= 2
        
        # 2. Stability analysis (most important factor) - skip in deep search
        if not is_deep_search:
            player_stable = self.count_stable_discs(game, player)
            opponent_stable = self.count_stable_discs(game, opponent)
            stability_score = player_stable - opponent_stable
        else:
            stability_score = 0  # Skip expensive calculation in deep search
        
        # 3. Frontier discs (vulnerability) - simplified in deep search
        if not is_deep_search:
            player_frontier = self.count_frontier_discs(game, player)
            opponent_frontier = self.count_frontier_discs(game, opponent)
            frontier_score = opponent_frontier - player_frontier  # Fewer frontier discs is better
        else:
            frontier_score = 0  # Skip in deep search
        
        # 4. Dynamic position weights
        position_weights = self.get_dynamic_position_weights(game)
        position_score = 0
        for row in range(8):
            for col in range(8):
                if game.board[row][col] == player:
                    position_score += position_weights[row][col]
                elif game.board[row][col] == opponent:
                    position_score -= position_weights[row][col]
        
        # 5. Mobility analysis
        player_moves = len(game.get_valid_moves(player))
        opponent_moves = len(game.get_valid_moves(opponent))
        mobility_score = player_moves - opponent_moves
        
        # 6. Potential mobility - simplified in deep search
        if not is_deep_search:
            player_potential = self.evaluate_potential_mobility(game, player)
            opponent_potential = self.evaluate_potential_mobility(game, opponent)
            potential_mobility_score = player_potential - opponent_potential
        else:
            potential_mobility_score = 0  # Skip in deep search
        
        # 7. Corner control (explicit)
        corner_score = 0
        for row, col in self.corners:
            if game.board[row][col] == player:
                corner_score += 25
            elif game.board[row][col] == opponent:
                corner_score -= 25
        
        # 8. Parity analysis (endgame factor)
        parity_score = self.evaluate_parity(game)
        if player == Player.BLACK:
            parity_score = parity_score  # Positive if even moves left
        else:
            parity_score = -parity_score  # Reverse for white
        
        # 9. Enhanced edge evaluation
        edge_score = self._evaluate_edges(game, player, opponent)
        
        # 10. Tempo analysis (mid-game factor) - only for shallow searches
        tempo_score = 0
        if 0.3 <= game_phase < 0.8 and total_pieces > 16:  # Skip early in search
            tempo_score = self.evaluate_tempo(game, player) * 0.5  # Reduce weight
        
        # 11. Endgame-specific analysis - only when really needed
        endgame_score = 0
        if total_pieces > 50:
            endgame_score = self.evaluate_endgame_specifics(game, player)
        
        # Combine factors with sophisticated weighting based on game phase
        if game_phase < 0.3:  # Opening (0-30% filled)
            score = (stability_score * 100 +
                    frontier_score * 20 +
                    position_score * 0.8 +
                    mobility_score * 15 +
                    potential_mobility_score * 8 +
                    corner_score * 1.2 +
                    edge_score * 0.5 +
                    material_score * 0.3 +
                    endgame_score * 0.1)  # Minimal endgame influence
        elif game_phase < 0.7:  # Midgame (30-70% filled)
            score = (stability_score * 120 +
                    frontier_score * 25 +
                    position_score * 0.6 +
                    mobility_score * 12 +
                    potential_mobility_score * 6 +
                    corner_score * 1.5 +
                    edge_score * 0.7 +
                    material_score * 0.8 +
                    tempo_score * 1.0 +  # Tempo is important in midgame
                    endgame_score * 0.3)
        else:  # Endgame (70%+ filled)
            score = (stability_score * 80 +
                    frontier_score * 15 +
                    position_score * 0.3 +
                    mobility_score * 8 +
                    potential_mobility_score * 3 +
                    corner_score * 2.0 +
                    edge_score * 0.8 +
                    material_score * 3.0 +
                    parity_score * 50 +  # Parity is crucial in endgame
                    tempo_score * 0.3 +  # Less tempo importance
                    endgame_score * 2.0)  # Major endgame influence
        
        return score
    
    def _evaluate_edges(self, game: ReversiGame, player: Player, opponent: Player) -> float:
        """Evaluate edge stability"""
        edge_score = 0
        
        # Check top and bottom edges
        for col in range(8):
            if game.board[0][col] == player:
                edge_score += 5
            elif game.board[0][col] == opponent:
                edge_score -= 5
            
            if game.board[7][col] == player:
                edge_score += 5
            elif game.board[7][col] == opponent:
                edge_score -= 5
        
        # Check left and right edges
        for row in range(8):
            if game.board[row][0] == player:
                edge_score += 5
            elif game.board[row][0] == opponent:
                edge_score -= 5
            
            if game.board[row][7] == player:
                edge_score += 5
            elif game.board[row][7] == opponent:
                edge_score -= 5
        
        return edge_score
    
    def _get_board_hash(self, game: ReversiGame) -> str:
        """Get a hash key for the board state for caching"""
        return ''.join(''.join(str(cell.value) for cell in row) for row in game.board)
    
    def count_stable_discs(self, game: ReversiGame, player: Player) -> int:
        """Count discs that can never be flipped (with caching)"""
        # Check cache first
        board_hash = self._get_board_hash(game)
        cache_key = (board_hash, player.value)
        
        if cache_key in self._stability_cache:
            return self._stability_cache[cache_key]
        
        stable = [[False for _ in range(8)] for _ in range(8)]
        count = 0
        
        # Start with corners and build stability chains
        for corner_r, corner_c in self.corners:
            if game.board[corner_r][corner_c] == player:
                stable[corner_r][corner_c] = True
                count += 1
                
                # Extend stability along edges from this corner
                count += self._extend_stability_from_corner(game, player, stable, corner_r, corner_c)
        
        # Check for internal stable discs (completely surrounded by stable discs) 
        # Limit iterations for performance
        changed = True
        iterations = 0
        max_iterations = 3  # Limit to prevent slowdown
        while changed and iterations < max_iterations:
            changed = False
            iterations += 1
            for r in range(8):
                for c in range(8):
                    if (game.board[r][c] == player and not stable[r][c] and 
                        self._is_internally_stable(game, player, stable, r, c)):
                        stable[r][c] = True
                        count += 1
                        changed = True
        
        # Cache the result
        self._stability_cache[cache_key] = count
        return count
    
    def _extend_stability_from_corner(self, game: ReversiGame, player: Player, stable: list, corner_r: int, corner_c: int) -> int:
        """Extend stability along edges from a stable corner"""
        count = 0
        
        # Define edge directions from each corner
        if corner_r == 0 and corner_c == 0:  # Top-left
            directions = [(0, 1), (1, 0)]  # Right and down
        elif corner_r == 0 and corner_c == 7:  # Top-right
            directions = [(0, -1), (1, 0)]  # Left and down
        elif corner_r == 7 and corner_c == 0:  # Bottom-left
            directions = [(0, 1), (-1, 0)]  # Right and up
        else:  # Bottom-right (7, 7)
            directions = [(0, -1), (-1, 0)]  # Left and up
        
        for dr, dc in directions:
            r, c = corner_r + dr, corner_c + dc
            while (0 <= r < 8 and 0 <= c < 8 and 
                   game.board[r][c] == player and not stable[r][c]):
                stable[r][c] = True
                count += 1
                r += dr
                c += dc
        
        return count
    
    def _is_internally_stable(self, game: ReversiGame, player: Player, stable: list, r: int, c: int) -> bool:
        """Check if a disc is stable due to being surrounded by stable discs"""
        for dr, dc in self.directions:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8:
                if not stable[nr][nc] or game.board[nr][nc] != player:
                    # Check if this direction is blocked by edge or stable opponent
                    if not self._is_direction_stable(game, player, stable, r, c, dr, dc):
                        return False
            # If outside board, that direction is stable
        return True
    
    def _is_direction_stable(self, game: ReversiGame, player: Player, stable: list, r: int, c: int, dr: int, dc: int) -> bool:
        """Check if a direction from a disc is stable (can't be flanked)"""
        nr, nc = r + dr, c + dc
        while 0 <= nr < 8 and 0 <= nc < 8:
            if game.board[nr][nc] == Player.EMPTY:
                return False  # Gap means potential flanking
            elif game.board[nr][nc] != player:
                if stable[nr][nc]:  # Stable opponent piece blocks this direction
                    return True
                else:
                    return False  # Unstable opponent piece
            nr += dr
            nc += dc
        return True  # Reached edge
    
    def count_frontier_discs(self, game: ReversiGame, player: Player) -> int:
        """Count discs adjacent to empty squares (more vulnerable)"""
        frontier_count = 0
        
        for r in range(8):
            for c in range(8):
                if game.board[r][c] == player:
                    # Check if adjacent to any empty square
                    for dr, dc in self.directions:
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < 8 and 0 <= nc < 8 and 
                            game.board[nr][nc] == Player.EMPTY):
                            frontier_count += 1
                            break  # Count each disc only once
        
        return frontier_count
    
    def evaluate_parity(self, game: ReversiGame) -> int:
        """Analyze parity (who gets last move in regions)"""
        empty_count = 0
        for r in range(8):
            for c in range(8):
                if game.board[r][c] == Player.EMPTY:
                    empty_count += 1
        
        # Simple parity: even number of moves remaining favors current player
        # More sophisticated parity would analyze regions separately
        return 1 if empty_count % 2 == 0 else -1
    
    def evaluate_tempo(self, game: ReversiGame, player: Player) -> float:
        """Evaluate tempo advantages (simplified for speed)"""
        opponent = Player.WHITE if player == Player.BLACK else Player.BLACK
        
        player_moves = len(game.get_valid_moves(player))
        opponent_moves = len(game.get_valid_moves(opponent))
        
        # Simple tempo: having more moves while opponent has few is good
        if opponent_moves <= 2 and player_moves > 4:
            return 20  # Strong tempo advantage
        elif opponent_moves <= 4 and player_moves > 6:
            return 10  # Moderate tempo advantage
        
        return 0
    
    def _is_corresponding_corner_empty(self, game: ReversiGame, move: Tuple[int, int]) -> bool:
        """Check if the corner corresponding to an X or C square is empty"""
        r, c = move
        
        # Map X-squares and C-squares to their corners
        corner_map = {
            (1, 1): (0, 0), (0, 1): (0, 0), (1, 0): (0, 0),  # Top-left
            (1, 6): (0, 7), (0, 6): (0, 7), (1, 7): (0, 7),  # Top-right
            (6, 1): (7, 0), (6, 0): (7, 0), (7, 1): (7, 0),  # Bottom-left
            (6, 6): (7, 7), (6, 7): (7, 7), (7, 6): (7, 7)   # Bottom-right
        }
        
        corner = corner_map.get((r, c))
        if corner:
            return game.board[corner[0]][corner[1]] == Player.EMPTY
        return False
    
    def evaluate_endgame_specifics(self, game: ReversiGame, player: Player) -> float:
        """Special evaluation for endgame positions"""
        black_count, white_count = game.get_score()
        total_pieces = black_count + white_count
        
        if total_pieces < 50:  # Not endgame yet
            return 0
        
        empty_count = 64 - total_pieces
        endgame_score = 0
        
        # In deep endgame, every move matters enormously
        if empty_count <= 10:
            # Perfect play territory - use exact counting if possible
            if empty_count <= 6:
                # Could implement perfect endgame solver here
                pass
            
            # Mobility is crucial in endgame
            player_moves = len(game.get_valid_moves(player))
            opponent = Player.WHITE if player == Player.BLACK else Player.BLACK
            opponent_moves = len(game.get_valid_moves(opponent))
            
            if player_moves == 0 and opponent_moves > 0:
                endgame_score -= 100  # Forced to pass
            elif opponent_moves == 0 and player_moves > 0:
                endgame_score += 100  # Opponent forced to pass
            
            # Every piece differential is magnified
            if player == Player.BLACK:
                piece_diff = black_count - white_count
            else:
                piece_diff = white_count - black_count
            
            endgame_score += piece_diff * (10 - empty_count) * 2
        
        return endgame_score
    
    def evaluate_potential_mobility(self, game: ReversiGame, player: Player) -> int:
        """Count squares that could potentially become legal moves"""
        opponent = Player.WHITE if player == Player.BLACK else Player.BLACK
        potential_moves = set()
        
        # Find all empty squares adjacent to opponent pieces
        for r in range(8):
            for c in range(8):
                if game.board[r][c] == opponent:
                    for dr, dc in self.directions:
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < 8 and 0 <= nc < 8 and 
                            game.board[nr][nc] == Player.EMPTY):
                            potential_moves.add((nr, nc))
        
        return len(potential_moves)
    
    def get_dynamic_position_weights(self, game: ReversiGame) -> list:
        """Get position weights adjusted for current board state"""
        weights = [row[:] for row in self.base_position_weights]  # Copy base weights
        
        # Adjust X-squares and C-squares based on corner control
        for i, (corner_r, corner_c) in enumerate(self.corners):
            corner_controlled = game.board[corner_r][corner_c] != Player.EMPTY
            
            # Get the X-square and C-squares for this corner
            if i == 0:  # Top-left corner
                x_sq, c_sqs = (1, 1), [(0, 1), (1, 0)]
            elif i == 1:  # Top-right corner
                x_sq, c_sqs = (1, 6), [(0, 6), (1, 7)]
            elif i == 2:  # Bottom-left corner
                x_sq, c_sqs = (6, 1), [(6, 0), (7, 1)]
            else:  # Bottom-right corner
                x_sq, c_sqs = (6, 6), [(6, 7), (7, 6)]
            
            if not corner_controlled:
                # Make X-square and C-squares very dangerous
                weights[x_sq[0]][x_sq[1]] = -100
                for cr, cc in c_sqs:
                    weights[cr][cc] = -80
            else:
                # Corner is controlled, X and C squares are safer
                weights[x_sq[0]][x_sq[1]] = max(-10, weights[x_sq[0]][x_sq[1]])
                for cr, cc in c_sqs:
                    weights[cr][cc] = max(5, weights[cr][cc])
        
        return weights
    
    def quiescence_search(self, game: ReversiGame, alpha: float, beta: float, 
                         maximizing_player: bool, player: Player, depth: int) -> float:
        """Quiescence search to evaluate tactical sequences"""
        if depth <= 0 or game.is_game_over():
            return self.evaluate_position(game, player, depth)
        
        current_player = player if maximizing_player else (Player.WHITE if player == Player.BLACK else Player.BLACK)
        valid_moves = game.get_valid_moves(current_player)
        
        if not valid_moves:
            # Pass turn and continue search
            return self.quiescence_search(game, alpha, beta, not maximizing_player, player, depth - 1)
        
        # Only consider "quiet" moves (high-value positions) in quiescence
        tactical_moves = self._get_tactical_moves(game, current_player, valid_moves)
        
        if not tactical_moves:
            return self.evaluate_position(game, player, depth)
        
        if maximizing_player:
            max_eval = float('-inf')
            for move in tactical_moves:
                row, col = move
                game_copy = game.copy()
                game_copy.make_move(row, col, current_player)
                eval_score = self.quiescence_search(game_copy, alpha, beta, False, player, depth - 1)
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for move in tactical_moves:
                row, col = move
                game_copy = game.copy()
                game_copy.make_move(row, col, current_player)
                eval_score = self.quiescence_search(game_copy, alpha, beta, True, player, depth - 1)
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            return min_eval
    
    def _get_tactical_moves(self, game: ReversiGame, player: Player, valid_moves: list) -> list:
        """Filter moves to only tactical/forcing moves for quiescence search"""
        tactical_moves = []
        
        for move in valid_moves:
            row, col = move
            # Consider corners and moves that flip many pieces as tactical
            if (row, col) in self.corners:
                tactical_moves.append(move)
            else:
                # Check how many pieces this move flips
                game_copy = game.copy()
                original_score = game_copy.get_score()
                game_copy.make_move(row, col, player)
                new_score = game_copy.get_score()
                
                if player == Player.BLACK:
                    pieces_flipped = new_score[0] - original_score[0] - 1  # -1 for the placed piece
                else:
                    pieces_flipped = new_score[1] - original_score[1] - 1
                
                # Include moves that flip 3+ pieces
                if pieces_flipped >= 3:
                    tactical_moves.append(move)
        
        return tactical_moves
    
    def _order_moves(self, game: ReversiGame, player: Player, valid_moves: list) -> list:
        """Order moves for better alpha-beta pruning efficiency"""
        if not valid_moves:
            return []
        
        move_scores = []
        for move in valid_moves:
            row, col = move
            score = 0
            
            # Prioritize corners
            if (row, col) in self.corners:
                score += 1000
            
            # Penalize X-squares and C-squares if corner not controlled
            elif (row, col) in self.x_squares:
                score -= 500
            elif (row, col) in self.c_squares:
                score -= 300
            
            # Consider position weight
            score += self.base_position_weights[row][col]
            
            # Quick evaluation of pieces gained
            game_copy = game.copy()
            original_count = game_copy.get_score()
            game_copy.make_move(row, col, player)
            new_count = game_copy.get_score()
            
            if player == Player.BLACK:
                pieces_gained = new_count[0] - original_count[0]
            else:
                pieces_gained = new_count[1] - original_count[1]
            
            score += pieces_gained * 2
            
            move_scores.append((score, move))
        
        # Sort by score (highest first for better pruning)
        move_scores.sort(key=lambda x: x[0], reverse=True)
        return [move for _, move in move_scores]
    
    def minimax(self, game: ReversiGame, depth: int, alpha: float, beta: float,
                maximizing_player: bool, player: Player) -> Tuple[float, Optional[Tuple[int, int]]]:
        """
        Enhanced minimax algorithm with alpha-beta pruning and move ordering.
        Returns (evaluation_score, best_move)
        """
        if depth == 0 or game.is_game_over():
            if depth == 0 and not game.is_game_over():
                # Use quiescence search for better tactical evaluation (reduced depth)
                return self.quiescence_search(game, alpha, beta, maximizing_player, player, 2), None
            return self.evaluate_position(game, player, depth), None
        
        current_player = player if maximizing_player else (Player.WHITE if player == Player.BLACK else Player.BLACK)
        valid_moves = game.get_valid_moves(current_player)
        
        # If no valid moves, pass turn
        if not valid_moves:
            return self.minimax(game, depth - 1, alpha, beta, not maximizing_player, player)
        
        # Order moves for better alpha-beta pruning
        ordered_moves = self._order_moves(game, current_player, valid_moves)
        best_move = None
        
        if maximizing_player:
            max_eval = float('-inf')
            for move in ordered_moves:
                row, col = move
                # Make a copy and try the move
                game_copy = game.copy()
                game_copy.make_move(row, col, current_player)
                
                eval_score, _ = self.minimax(game_copy, depth - 1, alpha, beta, False, player)
                
                if eval_score > max_eval:
                    max_eval = eval_score
                    best_move = move
                
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning
            
            return max_eval, best_move
        else:
            min_eval = float('inf')
            for move in ordered_moves:
                row, col = move
                # Make a copy and try the move
                game_copy = game.copy()
                game_copy.make_move(row, col, current_player)
                
                eval_score, _ = self.minimax(game_copy, depth - 1, alpha, beta, True, player)
                
                if eval_score < min_eval:
                    min_eval = eval_score
                    best_move = move
                
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning
            
            return min_eval, best_move
    
    def get_best_move(self, game: ReversiGame, player: Player) -> Tuple[int, int]:
        """Get the best move for the given player"""
        # Get move analysis to ensure perfect consistency with analyze-moves endpoint
        analysis = self.get_move_analysis(game, player)
        if not analysis:
            return None
            
        # Find the move with the highest score (same logic as app.py sorting)
        best_position = max(analysis.items(), key=lambda x: x[1]['score'])[0]
        best_coords = analysis[best_position]['coords']
        return best_coords
    
    def _evaluate_single_move(self, game: ReversiGame, move: Tuple[int, int], player: Player, search_depth: int) -> Tuple[Tuple[int, int], float]:
        """Evaluate a single move - helper for parallel processing"""
        row, col = move
        game_copy = game.copy()
        game_copy.make_move(row, col, player)
        
        # Use minimax to evaluate the resulting position with adaptive depth
        score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
        return move, score
    
    def evaluate_all_moves(self, game: ReversiGame, player: Player) -> Dict[Tuple[int, int], float]:
        """
        Evaluate all valid moves and return a dictionary of move -> score.
        Higher scores are better for the player. Uses parallel processing and adaptive depth.
        """
        valid_moves = game.get_valid_moves(player)
        move_scores = {}
        
        if not valid_moves:
            return move_scores
        
        # Use adaptive depth based on complexity
        search_depth = self.get_adaptive_depth(len(valid_moves))
        print(f"   Using depth {search_depth} for {len(valid_moves)} moves")  # Debug info
        
        if self.use_parallel and len(valid_moves) > 1:
            # Parallel evaluation with adaptive depth and timeout
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Create evaluation tasks
                future_to_move = {executor.submit(self._evaluate_single_move, game, move, player, search_depth): move 
                                for move in valid_moves}
                
                # Collect results with timeout
                completed_moves = 0
                for future in concurrent.futures.as_completed(future_to_move, timeout=self.max_analysis_time):
                    try:
                        move, score = future.result()
                        move_scores[move] = score
                        completed_moves += 1
                    except concurrent.futures.TimeoutError:
                        print(f"   Timeout reached, completed {completed_moves}/{len(valid_moves)} moves")
                        break
                    except Exception as e:
                        # Fallback to sequential for this move
                        move = future_to_move[future]
                        row, col = move
                        game_copy = game.copy()
                        game_copy.make_move(row, col, player)
                        score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
                        move_scores[move] = score
                        completed_moves += 1
                
                # If we didn't complete all moves due to timeout, use quick evaluation for remaining
                if len(move_scores) < len(valid_moves):
                    remaining_moves = [move for move in valid_moves if move not in move_scores]
                    for move in remaining_moves:
                        # Quick evaluation - just material gain
                        row, col = move
                        game_copy = game.copy()
                        original_score = game.get_score()
                        game_copy.make_move(row, col, player)
                        new_score = game_copy.get_score()
                        
                        if player == Player.BLACK:
                            material_gain = new_score[0] - original_score[0]
                        else:
                            material_gain = new_score[1] - original_score[1]
                        
                        move_scores[move] = material_gain * 10  # Simple score based on pieces gained
        else:
            # Sequential evaluation (fallback or single move)
            for move in valid_moves:
                row, col = move
                game_copy = game.copy()
                game_copy.make_move(row, col, player)
                
                score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
                move_scores[move] = score
        
        return move_scores
    
    def _analyze_single_move(self, game: ReversiGame, move: Tuple[int, int], player: Player, search_depth: int) -> Tuple[str, Dict]:
        """Analyze a single move - helper for parallel processing"""
        row, col = move
        position = game.coords_to_position(row, col)
        
        # Make a copy and try the move
        game_copy = game.copy()
        original_score = game.get_score()
        game_copy.make_move(row, col, player)
        
        # Get the evaluation score with adaptive depth
        score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
        
        # Count pieces flipped
        new_score = game_copy.get_score()
        
        if player == Player.BLACK:
            pieces_gained = new_score[0] - original_score[0]
        else:
            pieces_gained = new_score[1] - original_score[1]
        
        analysis_data = {
            'coords': (row, col),
            'score': score,
            'pieces_gained': pieces_gained,
            'position_type': self._get_position_type(row, col)
        }
        
        return position, analysis_data
    
    def get_move_analysis(self, game: ReversiGame, player: Player) -> Dict[str, Dict]:
        """
        Get detailed analysis of all possible moves.
        Returns a dictionary with move positions as keys and analysis as values.
        Uses parallel processing and adaptive depth.
        """
        valid_moves = game.get_valid_moves(player)
        analysis = {}
        
        if not valid_moves:
            return analysis
        
        # Use adaptive depth based on complexity
        search_depth = self.get_adaptive_depth(len(valid_moves))
        
        if self.use_parallel and len(valid_moves) > 1:
            # Parallel analysis with adaptive depth
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Create analysis tasks
                future_to_move = {executor.submit(self._analyze_single_move, game, move, player, search_depth): move 
                                for move in valid_moves}
                
                # Collect results
                for future in concurrent.futures.as_completed(future_to_move):
                    try:
                        position, analysis_data = future.result()
                        analysis[position] = analysis_data
                    except Exception as e:
                        # Fallback to sequential for this move
                        move = future_to_move[future]
                        row, col = move
                        position = game.coords_to_position(row, col)
                        
                        # Make a copy and try the move
                        game_copy = game.copy()
                        original_score = game.get_score()
                        game_copy.make_move(row, col, player)
                        
                        # Get the evaluation score with adaptive depth
                        score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
                        
                        # Count pieces flipped
                        new_score = game_copy.get_score()
                        
                        if player == Player.BLACK:
                            pieces_gained = new_score[0] - original_score[0]
                        else:
                            pieces_gained = new_score[1] - original_score[1]
                        
                        analysis[position] = {
                            'coords': (row, col),
                            'score': score,
                            'pieces_gained': pieces_gained,
                            'position_type': self._get_position_type(row, col)
                        }
        else:
            # Sequential analysis (fallback or single move)
            for move in valid_moves:
                row, col = move
                position = game.coords_to_position(row, col)
                
                # Make a copy and try the move
                game_copy = game.copy()
                original_score = game.get_score()
                game_copy.make_move(row, col, player)
                
                # Get the evaluation score with adaptive depth
                score, _ = self.minimax(game_copy, search_depth - 1, float('-inf'), float('inf'), False, player)
                
                # Count pieces flipped
                new_score = game_copy.get_score()
                
                if player == Player.BLACK:
                    pieces_gained = new_score[0] - original_score[0]
                else:
                    pieces_gained = new_score[1] - original_score[1]
                
                analysis[position] = {
                    'coords': (row, col),
                    'score': score,
                    'pieces_gained': pieces_gained,
                    'position_type': self._get_position_type(row, col)
                }
        
        return analysis
    
    def _get_position_type(self, row: int, col: int) -> str:
        """Classify the type of position"""
        if (row, col) in [(0, 0), (0, 7), (7, 0), (7, 7)]:
            return "Corner"
        elif row == 0 or row == 7 or col == 0 or col == 7:
            return "Edge"
        elif row in [1, 6] or col in [1, 6]:
            return "Near Edge"
        else:
            return "Interior"