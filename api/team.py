"""
Team API implementation extending TeamBase.
Manages team creation, updates, and member management.
"""

import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from team_base import TeamBase
from api.storage import storage
from api.exceptions import ValidationError, NotFoundError, DuplicateError, OperationNotAllowedError


class TeamAPI(TeamBase):
    """Concrete implementation of TeamBase with JSON file storage."""
    
    TEAMS_FILE = 'teams.json'
    USERS_FILE = 'users.json'
    MAX_TEAM_MEMBERS = 50
    
    def create_team(self, request: str) -> str:
        """
        Create a new team.
        
        Args:
            request: JSON string with team details
            
        Returns:
            JSON string with team ID
            
        Raises:
            ValidationError: If validation fails
            DuplicateError: If team name already exists
            NotFoundError: If admin user not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        # Validate required fields
        if 'name' not in data:
            raise ValidationError("Field 'name' is required")
        if 'description' not in data:
            raise ValidationError("Field 'description' is required")
        if 'admin' not in data:
            raise ValidationError("Field 'admin' is required")
        
        name = data['name']
        description = data['description']
        admin_id = data['admin']
        
        # Validate constraints
        if not name or not isinstance(name, str):
            raise ValidationError("Field 'name' must be a non-empty string")
        if len(name) > 64:
            raise ValidationError("Field 'name' cannot exceed 64 characters")
        
        if not isinstance(description, str):
            raise ValidationError("Field 'description' must be a string")
        if len(description) > 128:
            raise ValidationError("Field 'description' cannot exceed 128 characters")
        
        # Verify admin user exists
        users = storage.load_data(self.USERS_FILE)
        if admin_id not in users:
            raise NotFoundError(f"Admin user with id '{admin_id}' not found")
        
        # Load existing teams
        teams = storage.load_data(self.TEAMS_FILE)
        
        # Check for duplicate name
        for team_id, team_data in teams.items():
            if team_data['name'] == name:
                raise DuplicateError(f"Team with name '{name}' already exists")
        
        # Create new team
        team_id = storage.generate_id()
        teams[team_id] = {
            'name': name,
            'description': description,
            'admin': admin_id,
            'members': [],  # Admin is not automatically added to members
            'creation_time': storage.get_timestamp()
        }
        
        # Save to file
        storage.save_data(self.TEAMS_FILE, teams)
        
        return json.dumps({'id': team_id})
    
    def list_teams(self) -> str:
        """
        List all teams.
        
        Returns:
            JSON string with list of teams
        """
        teams = storage.load_data(self.TEAMS_FILE)
        
        team_list = []
        for team_id, team_data in teams.items():
            team_list.append({
                'id': team_id,
                'name': team_data['name'],
                'description': team_data['description'],
                'creation_time': team_data['creation_time'],
                'admin': team_data['admin']
            })
        
        return json.dumps(team_list)
    
    def describe_team(self, request: str) -> str:
        """
        Get details of a specific team.
        
        Args:
            request: JSON string with team ID
            
        Returns:
            JSON string with team details
            
        Raises:
            NotFoundError: If team not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        team_id = data['id']
        teams = storage.load_data(self.TEAMS_FILE)
        
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        team_data = teams[team_id]
        return json.dumps({
            'id': team_id,
            'name': team_data['name'],
            'description': team_data['description'],
            'creation_time': team_data['creation_time'],
            'admin': team_data['admin']
        })
    
    def update_team(self, request: str) -> str:
        """
        Update team details.
        
        Args:
            request: JSON string with team ID and updated fields
            
        Returns:
            Empty JSON object on success
            
        Raises:
            ValidationError: If validation fails
            NotFoundError: If team or admin user not found
            DuplicateError: If new name conflicts with existing team
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        if 'team' not in data:
            raise ValidationError("Field 'team' is required")
        
        team_id = data['id']
        team_updates = data['team']
        
        teams = storage.load_data(self.TEAMS_FILE)
        
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        # Update name if provided
        if 'name' in team_updates:
            name = team_updates['name']
            if not name or not isinstance(name, str):
                raise ValidationError("Field 'name' must be a non-empty string")
            if len(name) > 64:
                raise ValidationError("Field 'name' cannot exceed 64 characters")
            
            # Check for duplicate name (excluding current team)
            for tid, tdata in teams.items():
                if tid != team_id and tdata['name'] == name:
                    raise DuplicateError(f"Team with name '{name}' already exists")
            
            teams[team_id]['name'] = name
        
        # Update description if provided
        if 'description' in team_updates:
            description = team_updates['description']
            if not isinstance(description, str):
                raise ValidationError("Field 'description' must be a string")
            if len(description) > 128:
                raise ValidationError("Field 'description' cannot exceed 128 characters")
            
            teams[team_id]['description'] = description
        
        # Update admin if provided
        if 'admin' in team_updates:
            admin_id = team_updates['admin']
            users = storage.load_data(self.USERS_FILE)
            if admin_id not in users:
                raise NotFoundError(f"Admin user with id '{admin_id}' not found")
            
            teams[team_id]['admin'] = admin_id
        
        storage.save_data(self.TEAMS_FILE, teams)
        return json.dumps({})
    
    def add_users_to_team(self, request: str):
        """
        Add users to a team.
        
        Args:
            request: JSON string with team ID and user IDs
            
        Raises:
            ValidationError: If validation fails or max members exceeded
            NotFoundError: If team or user not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        if 'users' not in data:
            raise ValidationError("Field 'users' is required")
        
        team_id = data['id']
        user_ids = data['users']
        
        if not isinstance(user_ids, list):
            raise ValidationError("Field 'users' must be a list")
        
        teams = storage.load_data(self.TEAMS_FILE)
        
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        # Verify all users exist
        users = storage.load_data(self.USERS_FILE)
        for user_id in user_ids:
            if user_id not in users:
                raise NotFoundError(f"User with id '{user_id}' not found")
        
        # Get current members
        current_members = set(teams[team_id].get('members', []))
        new_members = set(user_ids)
        
        # Check if adding would exceed max members
        total_members = current_members.union(new_members)
        if len(total_members) > self.MAX_TEAM_MEMBERS:
            raise ValidationError(f"Cannot add users: team would exceed maximum of {self.MAX_TEAM_MEMBERS} members")
        
        # Add new members
        teams[team_id]['members'] = list(total_members)
        
        storage.save_data(self.TEAMS_FILE, teams)
        return json.dumps({})
    
    def remove_users_from_team(self, request: str):
        """
        Remove users from a team.
        
        Args:
            request: JSON string with team ID and user IDs
            
        Raises:
            ValidationError: If validation fails
            NotFoundError: If team not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        if 'users' not in data:
            raise ValidationError("Field 'users' is required")
        
        team_id = data['id']
        user_ids = data['users']
        
        if not isinstance(user_ids, list):
            raise ValidationError("Field 'users' must be a list")
        
        teams = storage.load_data(self.TEAMS_FILE)
        
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        # Remove users from members list
        current_members = set(teams[team_id].get('members', []))
        users_to_remove = set(user_ids)
        updated_members = current_members - users_to_remove
        
        teams[team_id]['members'] = list(updated_members)
        
        storage.save_data(self.TEAMS_FILE, teams)
        return json.dumps({})
    
    def list_team_users(self, request: str):
        """
        List all users in a team.
        
        Args:
            request: JSON string with team ID
            
        Returns:
            JSON string with list of team members
            
        Raises:
            NotFoundError: If team not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        team_id = data['id']
        teams = storage.load_data(self.TEAMS_FILE)
        
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        member_ids = teams[team_id].get('members', [])
        users = storage.load_data(self.USERS_FILE)
        
        member_list = []
        for user_id in member_ids:
            if user_id in users:
                user_data = users[user_id]
                member_list.append({
                    'id': user_id,
                    'name': user_data['name'],
                    'display_name': user_data['display_name']
                })
        
        return json.dumps(member_list)
