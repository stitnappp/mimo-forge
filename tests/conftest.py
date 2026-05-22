"""Shared test fixtures."""

import pytest


@pytest.fixture
def sample_files():
    return [
        {
            "path": "app/main.py",
            "content": "def main():\n    print('hello')",
            "status": "modified",
            "additions": 2,
            "deletions": 0,
        },
        {
            "path": "app/utils.py",
            "content": "def helper():\n    return 42",
            "status": "added",
            "additions": 2,
            "deletions": 0,
        },
    ]
