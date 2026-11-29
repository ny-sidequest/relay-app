import pytest

from relay import config
from relay.engines.curriculum import Curriculum


@pytest.fixture(scope="session")
def cur() -> Curriculum:
    return Curriculum.from_files(config.SEED_DIR)
