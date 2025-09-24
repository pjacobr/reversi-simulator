#!/usr/bin/env python3

from flask import Flask, render_template, jsonify, request
import json
from datetime import datetime
from reversi import ReversiGame, Player
from ai_player import ReversiAI

app = Flask(__name__)
app.secret_key = 'reversi-simulator-key'

# Global game state (in production, you'd use sessions or a database)
game = ReversiGame()
ai = ReversiAI(depth=3, use_parallel=True)  # Optimized for deployment
user_player = Player.BLACK
setup_mode = False
# game_manager removed - using localStorage instead
game_mode = 'evaluate'  # 'game' or 'evaluate'
ai_auto_play = True

def player_to_string(player):
    """Convert Player enum to string"""
    if player == Player.BLACK:
        return 'black'
    elif player == Player.WHITE:
        return 'white'
    else:
        return 'empty'

def string_to_player(player_str):
    """Convert string to Player enum"""
    if player_str.lower() == 'black':
        return Player.BLACK
    elif player_str.lower() == 'white':
        return Player.WHITE
    else:
        return Player.EMPTY

def board_to_array():
    """Convert board to 2D array for JSON"""
    return [[player_to_string(game.board[row][col]) for col in range(8)] for row in range(8)]

@app.route('/')
def index():
    """Serve the main game page"""
    return render_template('index.html')

@app.route('/api/game-state')
def get_game_state():
    """Get current game state"""
    global game, user_player, setup_mode, game_manager, game_mode
    
    black_count, white_count = game.get_score()
    valid_moves = []
    
    if user_player and not setup_mode:
        valid_moves = [game.coords_to_position(row, col) for row, col in game.get_valid_moves(user_player)]
    
    # Determine current player for display
    current_player = None
    if game_mode == 'game':
        current_player = player_to_string(game.current_player)
    
    return jsonify({
        'board': board_to_array(),
        'score': {
            'black': black_count,
            'white': white_count
        },
        'user_player': player_to_string(user_player) if user_player else None,
        'setup_mode': setup_mode,
        'valid_moves': valid_moves,
        'game_over': game.is_game_over(),
        'current_player': current_player,
        'game_mode': game_mode,
        'winner': player_to_string(game.get_winner()) if game.is_game_over() and game.get_winner() else None
    })

@app.route('/api/reset', methods=['POST'])
def reset_game():
    """Reset the game board"""
    global game, setup_mode
    game.reset_board()
    setup_mode = False
    return jsonify({'success': True, 'message': 'Board reset to starting position'})

@app.route('/api/clear', methods=['POST'])
def clear_board():
    """Clear the game board"""
    global game, setup_mode
    game.clear_board()
    setup_mode = False
    return jsonify({'success': True, 'message': 'Board cleared'})

@app.route('/api/set-team', methods=['POST'])
def set_team():
    """Set the user's team"""
    global user_player
    data = request.json
    team = data.get('team', '').lower()
    
    if team in ['black', 'white']:
        user_player = string_to_player(team)
        return jsonify({'success': True, 'message': f'Team set to {team.title()}'})
    else:
        return jsonify({'success': False, 'message': 'Invalid team. Use black or white.'})

@app.route('/api/toggle-setup', methods=['POST'])
def toggle_setup():
    """Toggle setup mode"""
    global setup_mode
    setup_mode = not setup_mode
    message = 'Entered setup mode' if setup_mode else 'Exited setup mode'
    return jsonify({'success': True, 'message': message, 'setup_mode': setup_mode})

@app.route('/api/place-piece', methods=['POST'])
def place_piece():
    """Place a piece on the board (for setup mode)"""
    global game
    data = request.json
    position = data.get('position', '')
    color = data.get('color', '')
    
    try:
        row, col = game.position_to_coords(position)
        player = string_to_player(color)
        
        if game.place_piece(row, col, player):
            piece_name = color.title() if color != 'empty' else 'Empty'
            return jsonify({'success': True, 'message': f'Placed {piece_name} piece at {position}'})
        else:
            return jsonify({'success': False, 'message': 'Invalid position'})
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/make-move', methods=['POST'])
def make_move():
    """Make a move on the board"""
    global game, user_player, ai, game_mode, ai_auto_play
    data = request.json
    position = data.get('position', '')
    
    if not user_player:
        return jsonify({'success': False, 'message': 'Please set your team first'})
    
    try:
        row, col = game.position_to_coords(position)
        
        if game.make_move(row, col, user_player):
            response = {'success': True, 'message': f'Move made: {position}'}
            
            # In game mode, make AI move automatically
            if game_mode == 'game' and ai_auto_play and not game.is_game_over():
                ai_player = Player.WHITE if user_player == Player.BLACK else Player.BLACK
                
                # Check if AI has valid moves
                if game.has_valid_moves(ai_player):
                    ai_move = ai.get_best_move(game, ai_player)
                    if ai_move:
                        game.make_move(ai_move[0], ai_move[1], ai_player)
                        ai_position = game.coords_to_position(ai_move[0], ai_move[1])
                        response['ai_move'] = ai_position
                        response['message'] += f' | AI played: {ai_position}'
            
            return jsonify(response)
        else:
            return jsonify({'success': False, 'message': f'Invalid move: {position}'})
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/analyze-moves')
def analyze_moves():
    """Get detailed analysis of all possible moves"""
    global game, user_player, ai
    
    if not user_player:
        return jsonify({'success': False, 'message': 'Please set your team first'})
    
    try:
        analysis = ai.get_move_analysis(game, user_player)
        
        # Convert to format suitable for JSON
        moves_analysis = []
        for position, data in analysis.items():
            moves_analysis.append({
                'position': position,
                'score': round(data['score'], 1),
                'pieces_gained': data['pieces_gained'],
                'position_type': data['position_type'],
                'coords': data['coords']
            })
        
        # Sort by score (best first)
        moves_analysis.sort(key=lambda x: x['score'], reverse=True)
        
        return jsonify({
            'success': True,
            'moves': moves_analysis,
            'best_move': moves_analysis[0] if moves_analysis else None
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Note: /api/best-move endpoint removed - functionality merged into /api/analyze-moves

@app.route('/api/valid-moves')
def get_valid_moves():
    """Get all valid moves for the current player"""
    global game, user_player
    
    if not user_player:
        return jsonify({'success': False, 'message': 'Please set your team first'})
    
    valid_moves = game.get_valid_moves(user_player)
    positions = [game.coords_to_position(row, col) for row, col in valid_moves]
    
    return jsonify({
        'success': True,
        'moves': positions,
        'count': len(positions)
    })

@app.route('/api/export-game', methods=['GET'])
def export_game():
    """Export current game state for frontend localStorage"""
    global game, user_player, game_mode
    
    try:
        black_count, white_count = game.get_score()
        
        game_data = {
            'board': board_to_array(),
            'current_player': player_to_string(game.current_player),
            'score': {
                'black': black_count,
                'white': white_count
            },
            'user_player': player_to_string(user_player) if user_player else None,
            'game_mode': game_mode,
            'game_over': game.is_game_over(),
            'winner': player_to_string(game.get_winner()) if game.is_game_over() and game.get_winner() else None,
            'timestamp': datetime.now().isoformat(),
            'version': '2.0'
        }
        
        return jsonify({
            'success': True,
            'game_data': game_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error exporting game: {str(e)}'
        })

@app.route('/api/import-game', methods=['POST'])
def import_game():
    """Import game state from frontend localStorage"""
    global game, user_player, setup_mode, game_mode
    
    data = request.json
    game_data = data.get('game_data', {})
    
    if not game_data:
        return jsonify({'success': False, 'message': 'Game data is required'})
    
    try:
        # Validate game data structure
        required_fields = ['board', 'current_player']
        for field in required_fields:
            if field not in game_data:
                return jsonify({'success': False, 'message': f'Missing required field: {field}'})
        
        # Validate board structure
        board = game_data['board']
        if len(board) != 8 or any(len(row) != 8 for row in board):
            return jsonify({'success': False, 'message': 'Invalid board structure'})
        
        # Clear the current game
        game.clear_board()
        
        # Load the board state
        for row in range(8):
            for col in range(8):
                piece_str = board[row][col]
                if piece_str != 'empty':
                    game.board[row][col] = string_to_player(piece_str)
        
        # Set game state
        game.current_player = string_to_player(game_data['current_player'])
        
        # Restore user settings
        if 'user_player' in game_data and game_data['user_player']:
            user_player = string_to_player(game_data['user_player'])
        
        if 'game_mode' in game_data:
            game_mode = game_data['game_mode']
        
        # Exit setup mode when loading a game
        setup_mode = False
        
        return jsonify({
            'success': True,
            'message': 'Game loaded successfully'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error importing game: {str(e)}'
        })

# File-based save/load endpoints removed - using localStorage instead

@app.route('/api/set-mode', methods=['POST'])
def set_mode():
    """Set the application mode (game or evaluate)"""
    global game_mode, setup_mode
    data = request.json
    mode = data.get('mode', '').lower()
    
    if mode in ['game', 'evaluate']:
        game_mode = mode
        
        # Reset setup mode when switching
        setup_mode = False
        
        # In game mode, ensure we have a user player set
        if mode == 'game':
            global user_player
            if not user_player:
                user_player = Player.BLACK  # Default to black
        
        return jsonify({
            'success': True, 
            'message': f'Mode set to {mode.title()}',
            'mode': mode
        })
    else:
        return jsonify({
            'success': False, 
            'message': 'Invalid mode. Use "game" or "evaluate".'
        })

if __name__ == '__main__':
    import os
    # Use environment variables for deployment
    port = int(os.environ.get('PORT', 5001))
    host = os.environ.get('HOST', '0.0.0.0')
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    app.run(debug=debug, host=host, port=port)
