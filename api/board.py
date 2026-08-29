"""
Project Board API implementation extending ProjectBoardBase.
Manages boards, tasks, and board export functionality.
"""

import json
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from project_board_base import ProjectBoardBase
from api.storage import storage
from api.exceptions import ValidationError, NotFoundError, DuplicateError, OperationNotAllowedError


class BoardAPI(ProjectBoardBase):
    """Concrete implementation of ProjectBoardBase with JSON file storage."""
    
    BOARDS_FILE = 'boards.json'
    TASKS_FILE = 'tasks.json'
    TEAMS_FILE = 'teams.json'
    USERS_FILE = 'users.json'
    OUT_FOLDER = 'out'
    
    STATUS_OPEN = 'OPEN'
    STATUS_CLOSED = 'CLOSED'
    
    TASK_STATUS_OPEN = 'OPEN'
    TASK_STATUS_IN_PROGRESS = 'IN_PROGRESS'
    TASK_STATUS_COMPLETE = 'COMPLETE'
    
    def create_board(self, request: str):
        """
        Create a new board.
        
        Args:
            request: JSON string with board details
            
        Returns:
            JSON string with board ID
            
        Raises:
            ValidationError: If validation fails
            DuplicateError: If board name already exists for the team
            NotFoundError: If team not found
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
        if 'team_id' not in data:
            raise ValidationError("Field 'team_id' is required")
        
        name = data['name']
        description = data['description']
        team_id = data['team_id']
        
        # Validate constraints
        if not name or not isinstance(name, str):
            raise ValidationError("Field 'name' must be a non-empty string")
        if len(name) > 64:
            raise ValidationError("Field 'name' cannot exceed 64 characters")
        
        if not isinstance(description, str):
            raise ValidationError("Field 'description' must be a string")
        if len(description) > 128:
            raise ValidationError("Field 'description' cannot exceed 128 characters")
        
        # Verify team exists
        teams = storage.load_data(self.TEAMS_FILE)
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        # Load existing boards
        boards = storage.load_data(self.BOARDS_FILE)
        
        # Check for duplicate name within the same team
        for board_id, board_data in boards.items():
            if board_data['team_id'] == team_id and board_data['name'] == name:
                raise DuplicateError(f"Board with name '{name}' already exists for this team")
        
        # Create new board
        board_id = storage.generate_id()
        boards[board_id] = {
            'name': name,
            'description': description,
            'team_id': team_id,
            'status': self.STATUS_OPEN,
            'creation_time': storage.get_timestamp(),
            'end_time': None
        }
        
        # Save to file
        storage.save_data(self.BOARDS_FILE, boards)
        
        return json.dumps({'id': board_id})
    
    def close_board(self, request: str) -> str:
        """
        Close a board.
        
        Args:
            request: JSON string with board ID
            
        Returns:
            Empty JSON object on success
            
        Raises:
            NotFoundError: If board not found
            OperationNotAllowedError: If not all tasks are complete
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        board_id = data['id']
        boards = storage.load_data(self.BOARDS_FILE)
        
        if board_id not in boards:
            raise NotFoundError(f"Board with id '{board_id}' not found")
        
        # Check if all tasks are complete
        tasks = storage.load_data(self.TASKS_FILE)
        for task_id, task_data in tasks.items():
            if task_data['board_id'] == board_id:
                if task_data['status'] != self.TASK_STATUS_COMPLETE:
                    raise OperationNotAllowedError(
                        "Cannot close board: all tasks must be marked as COMPLETE"
                    )
        
        # Close the board
        boards[board_id]['status'] = self.STATUS_CLOSED
        boards[board_id]['end_time'] = storage.get_timestamp()
        
        storage.save_data(self.BOARDS_FILE, boards)
        return json.dumps({})
    
    def add_task(self, request: str) -> str:
        """
        Add a task to a board.
        
        Args:
            request: JSON string with task details
            
        Returns:
            JSON string with task ID
            
        Raises:
            ValidationError: If validation fails
            NotFoundError: If board or user not found
            DuplicateError: If task title already exists on the board
            OperationNotAllowedError: If board is closed
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        # Validate required fields
        if 'title' not in data:
            raise ValidationError("Field 'title' is required")
        if 'description' not in data:
            raise ValidationError("Field 'description' is required")
        if 'user_id' not in data:
            raise ValidationError("Field 'user_id' is required")
        if 'board_id' not in data:
            raise ValidationError("Field 'board_id' is required")
        
        title = data['title']
        description = data['description']
        user_id = data['user_id']
        board_id = data['board_id']
        
        # Validate constraints
        if not title or not isinstance(title, str):
            raise ValidationError("Field 'title' must be a non-empty string")
        if len(title) > 64:
            raise ValidationError("Field 'title' cannot exceed 64 characters")
        
        if not isinstance(description, str):
            raise ValidationError("Field 'description' must be a string")
        if len(description) > 128:
            raise ValidationError("Field 'description' cannot exceed 128 characters")
        
        # Verify board exists and is open
        boards = storage.load_data(self.BOARDS_FILE)
        if board_id not in boards:
            raise NotFoundError(f"Board with id '{board_id}' not found")
        
        if boards[board_id]['status'] != self.STATUS_OPEN:
            raise OperationNotAllowedError("Cannot add task to a closed board")
        
        # Verify user exists
        users = storage.load_data(self.USERS_FILE)
        if user_id not in users:
            raise NotFoundError(f"User with id '{user_id}' not found")
        
        # Load existing tasks
        tasks = storage.load_data(self.TASKS_FILE)
        
        # Check for duplicate title within the same board
        for task_id, task_data in tasks.items():
            if task_data['board_id'] == board_id and task_data['title'] == title:
                raise DuplicateError(f"Task with title '{title}' already exists on this board")
        
        # Create new task
        task_id = storage.generate_id()
        tasks[task_id] = {
            'title': title,
            'description': description,
            'user_id': user_id,
            'board_id': board_id,
            'status': self.TASK_STATUS_OPEN,
            'creation_time': storage.get_timestamp()
        }
        
        # Save to file
        storage.save_data(self.TASKS_FILE, tasks)
        
        return json.dumps({'id': task_id})
    
    def update_task_status(self, request: str):
        """
        Update the status of a task.
        
        Args:
            request: JSON string with task ID and new status
            
        Raises:
            ValidationError: If validation fails or invalid status
            NotFoundError: If task not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        if 'status' not in data:
            raise ValidationError("Field 'status' is required")
        
        task_id = data['id']
        new_status = data['status']
        
        # Validate status
        valid_statuses = [self.TASK_STATUS_OPEN, self.TASK_STATUS_IN_PROGRESS, self.TASK_STATUS_COMPLETE]
        if new_status not in valid_statuses:
            raise ValidationError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
        
        tasks = storage.load_data(self.TASKS_FILE)
        
        if task_id not in tasks:
            raise NotFoundError(f"Task with id '{task_id}' not found")
        
        # Update task status
        tasks[task_id]['status'] = new_status
        
        storage.save_data(self.TASKS_FILE, tasks)
        return json.dumps({})
    
    def list_boards(self, request: str) -> str:
        """
        List all boards for a team.
        
        Args:
            request: JSON string with team ID
            
        Returns:
            JSON string with list of boards
            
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
        
        # Verify team exists
        teams = storage.load_data(self.TEAMS_FILE)
        if team_id not in teams:
            raise NotFoundError(f"Team with id '{team_id}' not found")
        
        boards = storage.load_data(self.BOARDS_FILE)
        
        board_list = []
        for board_id, board_data in boards.items():
            if board_data['team_id'] == team_id:
                board_list.append({
                    'id': board_id,
                    'name': board_data['name']
                })
        
        return json.dumps(board_list)
    
    def export_board(self, request: str) -> str:
        """
        Export a board to a text file.
        
        Args:
            request: JSON string with board ID
            
        Returns:
            JSON string with output file name
            
        Raises:
            NotFoundError: If board not found
        """
        try:
            data = json.loads(request)
        except json.JSONDecodeError:
            raise ValidationError("Invalid JSON format")
        
        if 'id' not in data:
            raise ValidationError("Field 'id' is required")
        
        board_id = data['id']
        boards = storage.load_data(self.BOARDS_FILE)
        
        if board_id not in boards:
            raise NotFoundError(f"Board with id '{board_id}' not found")
        
        board_data = boards[board_id]
        
        # Load related data
        tasks = storage.load_data(self.TASKS_FILE)
        users = storage.load_data(self.USERS_FILE)
        teams = storage.load_data(self.TEAMS_FILE)
        
        # Get board tasks
        board_tasks = {tid: tdata for tid, tdata in tasks.items() if tdata['board_id'] == board_id}
        
        # Create output
        output_lines = []
        output_lines.append("=" * 80)
        output_lines.append(f"BOARD: {board_data['name']}")
        output_lines.append("=" * 80)
        output_lines.append(f"Description: {board_data['description']}")
        output_lines.append(f"Status: {board_data['status']}")
        output_lines.append(f"Created: {board_data['creation_time']}")
        
        if board_data['end_time']:
            output_lines.append(f"Closed: {board_data['end_time']}")
        
        # Get team info
        team_id = board_data['team_id']
        team_name = teams[team_id]['name'] if team_id in teams else 'Unknown'
        output_lines.append(f"Team: {team_name}")
        output_lines.append("")
        
        # Task summary
        output_lines.append("-" * 80)
        output_lines.append(f"TASKS ({len(board_tasks)} total)")
        output_lines.append("-" * 80)
        output_lines.append("")
        
        # Group tasks by status
        tasks_by_status = {
            self.TASK_STATUS_COMPLETE: [],
            self.TASK_STATUS_IN_PROGRESS: [],
            self.TASK_STATUS_OPEN: []
        }
        
        for task_id, task_data in board_tasks.items():
            status = task_data['status']
            if status in tasks_by_status:
                tasks_by_status[status].append((task_id, task_data))
        
        # Display tasks by status
        for status in [self.TASK_STATUS_COMPLETE, self.TASK_STATUS_IN_PROGRESS, self.TASK_STATUS_OPEN]:
            task_list = tasks_by_status[status]
            output_lines.append(f"[{status}] - {len(task_list)} task(s)")
            output_lines.append("")
            
            for task_id, task_data in task_list:
                assigned_user = users.get(task_data['user_id'], {})
                user_name = assigned_user.get('display_name', 'Unknown User')
                
                output_lines.append(f"  • {task_data['title']}")
                output_lines.append(f"    ID: {task_id}")
                output_lines.append(f"    Description: {task_data['description']}")
                output_lines.append(f"    Assigned to: {user_name}")
                output_lines.append(f"    Created: {task_data['creation_time']}")
                output_lines.append("")
        
        output_lines.append("=" * 80)
        output_lines.append("End of Board Export")
        output_lines.append("=" * 80)
        
        # Create output directory if it doesn't exist
        out_dir = Path(self.OUT_FOLDER)
        out_dir.mkdir(exist_ok=True)
        
        # Generate filename
        safe_name = "".join(c if c.isalnum() else "_" for c in board_data['name'])
        filename = f"{safe_name}_{board_id[:8]}.txt"
        filepath = out_dir / filename
        
        # Write to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(output_lines))
        
        return json.dumps({'out_file': filename})
