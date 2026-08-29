"""
File storage manager for JSON-based persistence.
Handles thread-safe file operations for the db/ folder.
"""

import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path


class StorageManager:
    """Manages JSON file storage with thread-safe operations."""
    
    def __init__(self, db_folder='db'):
        self.db_folder = Path(db_folder)
        self.db_folder.mkdir(exist_ok=True)
        self._locks = {}
        self._lock = threading.Lock()
    
    def _get_file_lock(self, filename):
        """Get or create a lock for a specific file."""
        with self._lock:
            if filename not in self._locks:
                self._locks[filename] = threading.Lock()
            return self._locks[filename]
    
    def _get_file_path(self, filename):
        """Get the full path for a data file."""
        return self.db_folder / filename
    
    def load_data(self, filename):
        """
        Load data from a JSON file.
        
        Args:
            filename: Name of the file (e.g., 'users.json')
            
        Returns:
            dict: Loaded data or empty dict if file doesn't exist
        """
        file_lock = self._get_file_lock(filename)
        file_path = self._get_file_path(filename)
        
        with file_lock:
            if not file_path.exists():
                return {}
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
    
    def save_data(self, filename, data):
        """
        Save data to a JSON file atomically.
        
        Args:
            filename: Name of the file (e.g., 'users.json')
            data: Dictionary to save
        """
        file_lock = self._get_file_lock(filename)
        file_path = self._get_file_path(filename)
        
        with file_lock:
            # Write to temporary file first
            temp_path = file_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            temp_path.replace(file_path)
    
    @staticmethod
    def generate_id():
        """Generate a unique ID using UUID4."""
        return str(uuid.uuid4())
    
    @staticmethod
    def get_timestamp():
        """Get current timestamp in ISO format."""
        return datetime.utcnow().isoformat() + 'Z'


# Global storage instance
storage = StorageManager()
