import pytest

from relay import config
from relay.engines.curriculum import Curriculum


@pytest.fixture(scope="session")
def cur() -> Curriculum:
    return Curriculum.from_files(config.SEED_DIR)


@pytest.fixture(autouse=True)
def keyless_environment(monkeypatch):
    """Tests never depend on, or spend, whatever keys the developer has set."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "SARVAM_API_KEY",
                 "RELAY_CLAUDE_MODEL"):
        monkeypatch.delenv(name, raising=False)
