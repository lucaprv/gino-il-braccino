import pytest
@pytest.fixture(autouse=True)
def _abilita(enable_custom_integrations): yield
