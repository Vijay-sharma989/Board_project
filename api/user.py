"""
User API implementation extending UserBase.
Manages user creation, updates, and queries.
"""

import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from user_base import UserBase
from api.storage import storage
from api.exceptions import ValidationError, NotFoundError, DuplicateError


class UserAPI(UserBase):
    """Concrete implementation of UserBase with JSON file storage."""
    
    USERS_FILE = 'users.json'
    TEAMS_FILE = 'teams.json'
    
    def create_user(self, request: str) -> str:
        """
        Create a new user.
        
        Args:
            request: JSON string with user details
            
        Returns:
            JSON string with user ID
            
        Raises:
            ValidationError: If validation fails
            DuplicateError: If username already exists
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        # Validate required fields
        if 'name' not in data:
            raise ValidationError("Field 'name' is required")
        if 'display_name' not in data:
            raise ValidationError("Field 'display_name' is required")
        
        name = data['name']
        display_name = data['display_name']
        
        # Validate constraints
        if not name or not isinstance(name, str):
            raise ValidationError("Field 'name' must be a non-empty string")
        if len(name) > 64:
            raise ValidationError("Field 'name' cannot exceed 64 characters")
        
        if not display_name or not isinstance(display_name, str):
            raise ValidationError("Field 'display_name' must be a non-empty string")
        if len(display_name) > 64:
            raise ValidationError("Field 'display_name' cannot exceed 64 characters")
        
        # Load existing users
        users = storage.load_data(self.USERS_FILE)
        
        # Check for duplicate name
        for user_id, user_data in users.items():
            if user_data['name'] == name:
                raise DuplicateError(f"User with name '{name}' already exists")
        
        # Create new user
        user_id = storage.generate_id()
        users[user_id] = {
            'name': name,
            'display_name': display_name,
            'creation_time': storage.get_timestamp()
        }
        
        # Save to file
        storage.save_data(self.USERS_FILE, users)
        
        return json.dumps({'id': user_id})
    
    def list_users(self) -> str:
        """
        List all users.
        
        Returns:
            JSON string with list of users
        """
        users = storage.load_data(self.USERS_FILE)
        
        user_list = []
        for user_id, user_data in users.items():
            user_list.append({
                'id': user_id,
                'name': user_data['name'],
                'display_name': user_data['display_name'],
                'creation_time': user_data['creation_time']
            })
        
        return json.dumps(user_list)
    
    def describe_user(self, request: str) -> str:
        """
        Get details of a specific user.
        
        Args:
            request: JSON string with user ID
            
        Returns:
            JSON string with user details
            
        Raises:
            NotFoundError: If user not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        user_id = data['id']
        users = storage.load_data(self.USERS_FILE)
        
        if user_id not in users:
            raise NotFoundError(f"User with id '{user_id}' not found")
        
        user_data = users[user_id]
        return json.dumps({
            'id': user_id,
            'name': user_data['name'],
            'display_name': user_data['display_name'],
            'creation_time': user_data['creation_time']
        })
    
    def update_user(self, request: str) -> str:
        """
        Update user details.
        
        Args:
            request: JSON string with user ID and updated fields
            
        Returns:
            Empty string on success
            
        Raises:
            ValidationError: If trying to update name or validation fails
            NotFoundError: If user not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        if 'user' not in data:
            raise ValidationError("Field 'user' is required")
        
        user_id = data['id']
        user_updates = data['user']
        
        users = storage.load_data(self.USERS_FILE)
        
        if user_id not in users:
            raise NotFoundError(f"User with id '{user_id}' not found")
        
        # Validate: name cannot be updated
        if 'name' in user_updates:
            if user_updates['name'] != users[user_id]['name']:
                raise ValidationError("Field 'name' cannot be updated")
        
        # Update display_name if provided
        if 'display_name' in user_updates:
            display_name = user_updates['display_name']
            if not display_name or not isinstance(display_name, str):
                raise ValidationError("Field 'display_name' must be a non-empty string")
            if len(display_name) > 128:
                raise ValidationError("Field 'display_name' cannot exceed 128 characters")
            
            users[user_id]['display_name'] = display_name
        
        storage.save_data(self.USERS_FILE, users)
        return json.dumps({})
    
    def get_user_teams(self, request: str) -> str:
        """
        Get all teams a user belongs to.
        
        Args:
            request: JSON string with user ID
            
        Returns:
            JSON string with list of teams
            
        Raises:
            NotFoundError: If user not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        user_id = data['id']
        users = storage.load_data(self.USERS_FILE)
        
        if user_id not in users:
            raise NotFoundError(f"User with id '{user_id}' not found")
        
        teams = storage.load_data(self.TEAMS_FILE)
        user_teams = []
        
        for team_id, team_data in teams.items():
            # Check if user is in team members or is admin
            if user_id in team_data.get('members', []) or team_data.get('admin') == user_id:
                user_teams.append({
                    'id': team_id,
                    'name': team_data['name'],
                    'description': team_data['description'],
                    'creation_time': team_data['creation_time']
                })
        
        return json.dumps(user_teams)
