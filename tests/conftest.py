import os
import pytest

# Set test environment variables before importing app modules
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:test@localhost:5432/test_rfid")
os.environ.setdefault("PASSWORD_SALT", "test-salt-for-testing")
os.environ.setdefault("OPENAI_API_KEY", "")


@pytest.fixture
def anyio_backend():
    return "asyncio"
