"""
Flask REST API for Team Project Planner.
Provides HTTP endpoints for testing with Postman.
"""

from flask import Flask, request, jsonify
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.user import UserAPI
from api.team import TeamAPI
from api.board import BoardAPI
from api.exceptions import ValidationError, NotFoundError, DuplicateError, OperationNotAllowedError

app = Flask(__name__)

# Initialize API instances
user_api = UserAPI()
team_api = TeamAPI()
board_api = BoardAPI()


# Error handlers
@app.errorhandler(ValidationError)
def handle_validation_error(e):
    return jsonify({'error': 'Validation error', 'message': str(e)}), 400


@app.errorhandler(NotFoundError)
def handle_not_found_error(e):
    return jsonify({'error': 'Not found', 'message': str(e)}), 404


@app.errorhandler(DuplicateError)
def handle_duplicate_error(e):
    return jsonify({'error': 'Duplicate error', 'message': str(e)}), 409


@app.errorhandler(OperationNotAllowedError)
def handle_operation_not_allowed_error(e):
    return jsonify({'error': 'Operation not allowed', 'message': str(e)}), 403


@app.errorhandler(Exception)
def handle_generic_error(e):
    return jsonify({'error': 'Internal error', 'message': str(e)}), 500


# ============================================================================
# USER ENDPOINTS
# ============================================================================

@app.route('/users', methods=['POST'])
def create_user():
    """Create a new user."""
    data = request.get_json()
    result = user_api.create_user(request.get_data(as_text=True))
    return result, 201


@app.route('/users', methods=['GET'])
def list_users():
    """List all users."""
    result = user_api.list_users()
    return result, 200


@app.route('/users/<user_id>', methods=['GET'])
def describe_user(user_id):
    """Get details of a specific user."""
    import json
    request_data = json.dumps({'id': user_id})
    result = user_api.describe_user(request_data)
    return result, 200


@app.route('/users/<user_id>', methods=['PUT'])
def update_user(user_id):
    """Update a user."""
    import json
    data = request.get_json()
    request_data = json.dumps({
        'id': user_id,
        'user': data
    })
    result = user_api.update_user(request_data)
    return result, 200


@app.route('/users/<user_id>/teams', methods=['GET'])
def get_user_teams(user_id):
    """Get teams for a user."""
    import json
    request_data = json.dumps({'id': user_id})
    result = user_api.get_user_teams(request_data)
    return result, 200


# ============================================================================
# TEAM ENDPOINTS
# ============================================================================

@app.route('/teams', methods=['POST'])
def create_team():
    """Create a new team."""
    result = team_api.create_team(request.get_data(as_text=True))
    return result, 201


@app.route('/teams', methods=['GET'])
def list_teams():
    """List all teams."""
    result = team_api.list_teams()
    return result, 200


@app.route('/teams/<team_id>', methods=['GET'])
def describe_team(team_id):
    """Get details of a specific team."""
    import json
    request_data = json.dumps({'id': team_id})
    result = team_api.describe_team(request_data)
    return result, 200


@app.route('/teams/<team_id>', methods=['PUT'])
def update_team(team_id):
    """Update a team."""
    import json
    data = request.get_json()
    request_data = json.dumps({
        'id': team_id,
        'team': data
    })
    result = team_api.update_team(request_data)
    return result, 200


@app.route('/teams/<team_id>/users', methods=['POST'])
def add_users_to_team(team_id):
    """Add users to a team."""
    import json
    data = request.get_json()
    request_data = json.dumps({
        'id': team_id,
        'users': data.get('users', [])
    })
    result = team_api.add_users_to_team(request_data)
    return result, 200


@app.route('/teams/<team_id>/users', methods=['DELETE'])
def remove_users_from_team(team_id):
    """Remove users from a team."""
    import json
    data = request.get_json()
    request_data = json.dumps({
        'id': team_id,
        'users': data.get('users', [])
    })
    result = team_api.remove_users_from_team(request_data)
    return result, 200


@app.route('/teams/<team_id>/users', methods=['GET'])
def list_team_users(team_id):
    """List all users in a team."""
    import json
    request_data = json.dumps({'id': team_id})
    result = team_api.list_team_users(request_data)
    return result, 200


# ============================================================================
# BOARD ENDPOINTS
# ============================================================================

@app.route('/boards', methods=['POST'])
def create_board():
    """Create a new board."""
    result = board_api.create_board(request.get_data(as_text=True))
    return result, 201


@app.route('/boards/<board_id>', methods=['DELETE'])
def close_board(board_id):
    """Close a board."""
    import json
    request_data = json.dumps({'id': board_id})
    result = board_api.close_board(request_data)
    return result, 200


@app.route('/boards/<board_id>/export', methods=['GET'])
def export_board(board_id):
    """Export a board to file."""
    import json
    request_data = json.dumps({'id': board_id})
    result = board_api.export_board(request_data)
    return result, 200


@app.route('/teams/<team_id>/boards', methods=['GET'])
def list_boards(team_id):
    """List all boards for a team."""
    import json
    request_data = json.dumps({'id': team_id})
    result = board_api.list_boards(request_data)
    return result, 200


# ============================================================================
# TASK ENDPOINTS
# ============================================================================

@app.route('/tasks', methods=['POST'])
def add_task():
    """Add a task to a board."""
    result = board_api.add_task(request.get_data(as_text=True))
    return result, 201


@app.route('/tasks/<task_id>', methods=['PUT'])
def update_task_status(task_id):
    """Update task status."""
    import json
    data = request.get_json()
    request_data = json.dumps({
        'id': task_id,
        'status': data.get('status')
    })
    result = board_api.update_task_status(request_data)
    return result, 200


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'message': 'Team Project Planner API is running'
    }), 200


@app.route('/', methods=['GET'])
def index():
    """API documentation endpoint."""
    return jsonify({
        'name': 'Team Project Planner API',
        'version': '1.0.0',
        'endpoints': {
            'users': {
                'POST /users': 'Create user',
                'GET /users': 'List users',
                'GET /users/<id>': 'Describe user',
                'PUT /users/<id>': 'Update user',
                'GET /users/<id>/teams': 'Get user teams'
            },
            'teams': {
                'POST /teams': 'Create team',
                'GET /teams': 'List teams',
                'GET /teams/<id>': 'Describe team',
                'PUT /teams/<id>': 'Update team',
                'POST /teams/<id>/users': 'Add users to team',
                'DELETE /teams/<id>/users': 'Remove users from team',
                'GET /teams/<id>/users': 'List team users'
            },
            'boards': {
                'POST /boards': 'Create board',
                'DELETE /boards/<id>': 'Close board',
                'GET /boards/<id>/export': 'Export board',
                'GET /teams/<id>/boards': 'List team boards'
            },
            'tasks': {
                'POST /tasks': 'Add task',
                'PUT /tasks/<id>': 'Update task status'
            }
        }
    }), 200


if __name__ == '__main__':
    print("=" * 80)
    print("Team Project Planner API Server")
    print("=" * 80)
    print("Server starting on http://localhost:5000")
    print("API documentation: http://localhost:5000/")
    print("=" * 80)
    app.run(debug=True, host='0.0.0.0', port=5005)
