"""
Pytest configuration for AERAS integration tests
Optimized for faster test execution
"""

import pytest
import sys
import os

# Add section_b to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'section_b'))

# Test configuration
pytest.BACKEND_URL = "http://localhost:5000"
pytest.API_BASE = f"{pytest.BACKEND_URL}/api"
pytest.FAST_MODE = True  # Skip long sleep delays in tests

def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
