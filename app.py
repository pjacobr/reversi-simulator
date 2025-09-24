#!/usr/bin/env python3

from flask import Flask, render_template, jsonify, request
import json
from reversi import ReversiGame, Player
from ai_player import ReversiAI
from game_manager import GameManager

app = Flask(__name__)
app.secret_key = 'reversi-simulator-key'

# Global game state (in production, you'd use sessions or a database)
game = ReversiGame()
ai = ReversiAI(depth=3, use_parallel=True)  # Optimized for deployment
user_player = Player.BLACK
setup_mode = False
game_manager = GameManager()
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

@app.route('/api/save-game', methods=['POST'])
def save_game():
    """Save the current game state"""
    global game, user_player, game_manager
    
    data = request.json
    filename = data.get('filename', '')
    
    if not filename:
        # Generate automatic filename if none provided
        filename = game_manager.generate_filename("game")
    
    # Add metadata about the game
    metadata = {
        'user_player': player_to_string(user_player) if user_player else None,
        'saved_by': 'user',
        'game_type': 'reversi'
    }
    
    try:
        if game.save_to_file(filename, metadata):
            return jsonify({
                'success': True, 
                'message': f'Game saved as {filename}',
                'filename': filename
            })
        else:
            return jsonify({
                'success': False, 
                'message': 'Failed to save game'
            })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': f'Error saving game: {str(e)}'
        })

@app.route('/api/load-game', methods=['POST'])
def load_game():
    """Load a saved game state"""
    global game, user_player, setup_mode, game_manager
    
    data = request.json
    filename = data.get('filename', '')
    
    if not filename:
        return jsonify({'success': False, 'message': 'Filename is required'})
    
    # Validate the game file first
    if not game_manager.validate_game_file(filename):
        return jsonify({'success': False, 'message': 'Invalid or corrupted game file'})
    
    try:
        if game.load_from_file(filename):
            # Get game info to restore user settings
            game_info = game_manager.get_game_info(filename)
            if game_info and 'metadata' in game_info['game_data']:
                metadata = game_info['game_data']['metadata']
                saved_user_player = metadata.get('user_player')
                if saved_user_player:
                    user_player = string_to_player(saved_user_player)
            
            # Exit setup mode when loading a game
            setup_mode = False
            
            return jsonify({
                'success': True, 
                'message': f'Game loaded from {filename}',
                'filename': filename
            })
        else:
            return jsonify({
                'success': False, 
                'message': 'Failed to load game'
            })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': f'Error loading game: {str(e)}'
        })

@app.route('/api/saved-games')
def list_saved_games():
    """List all saved games"""
    global game_manager
    
    try:
        games = game_manager.list_saved_games()
        return jsonify({
            'success': True,
            'games': games,
            'count': len(games)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error listing games: {str(e)}'
        })

@app.route('/api/delete-game', methods=['POST'])
def delete_saved_game():
    """Delete a saved game"""
    global game_manager
    
    data = request.json
    filename = data.get('filename', '')
    
    if not filename:
        return jsonify({'success': False, 'message': 'Filename is required'})
    
    try:
        if game_manager.delete_saved_game(filename):
            return jsonify({
                'success': True,
                'message': f'Game {filename} deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Game file not found or could not be deleted'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error deleting game: {str(e)}'
        })

@app.route('/api/game-info/<filename>')
def get_game_info(filename):
    """Get detailed information about a saved game"""
    global game_manager
    
    try:
        game_info = game_manager.get_game_info(filename)
        if game_info:
            return jsonify({
                'success': True,
                'info': game_info
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Game file not found or invalid'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting game info: {str(e)}'
        })

@app.route('/api/save-directory-stats')
def get_save_directory_stats():
    """Get statistics about the saved games directory"""
    global game_manager
    
    try:
        stats = game_manager.get_save_directory_stats()
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting directory stats: {str(e)}'
        })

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
