import random

import pytest


@pytest.mark.flaky
def test_intentionally_flaky_demo():
    """Deliberately fails about half the time to demonstrate quarantine handling."""
    assert random.random() >= 0.5
