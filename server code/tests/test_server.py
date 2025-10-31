"""Unit tests for the MCP file system server"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import get_safe_path, BASE_DIR


class TestPathSecurity:
    """Test path security features"""
    
    def test_safe_path_within_base(self):
        """Test that paths within BASE_DIR are allowed"""
        safe_path = get_safe_path("test.txt")
        assert str(safe_path).startswith(str(BASE_DIR))
    
    def test_safe_path_prevents_traversal(self):
        """Test that directory traversal is prevented"""
        with pytest.raises(ValueError):
            get_safe_path("../../../etc/passwd")
    
    def test_safe_path_prevents_absolute(self):
        """Test that absolute paths outside BASE_DIR are prevented"""
        with pytest.raises(ValueError):
            get_safe_path("/etc/passwd")


class TestFileOperations:
    """Test file operations"""
    
    @pytest.fixture
    def temp_workspace(self):
        """Create a temporary workspace for testing"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    def test_create_and_read_file(self, temp_workspace):
        """Test file creation and reading"""
        test_file = temp_workspace / "test.txt"
        content = "Hello, MCP!"
        
        test_file.write_text(content)
        assert test_file.read_text() == content
    
    def test_delete_file(self, temp_workspace):
        """Test file deletion"""
        test_file = temp_workspace / "test.txt"
        test_file.write_text("test")
        
        assert test_file.exists()
        test_file.unlink()
        assert not test_file.exists()
    
    def test_create_directory(self, temp_workspace):
        """Test directory creation"""
        test_dir = temp_workspace / "test_dir"
        test_dir.mkdir()
        
        assert test_dir.exists()
        assert test_dir.is_dir()


if __name__ == "__main__":
    pytest.main([__file__])