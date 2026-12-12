import pytest

from clause_diff_viewer.synth import generate


@pytest.fixture(scope="session")
def seed1():
    return generate(1)
