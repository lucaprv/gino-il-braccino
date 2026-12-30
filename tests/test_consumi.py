from datetime import timedelta
import pytest
from homeassistant.util import dt as dt_util
from custom_components.gino_il_braccino.const import *
from .test_integrazione import casa, installa, opzioni

@pytest.fixture(autouse=True)
def _abilita(recorder_mock, enable_custom_integrations):
    """Il registratore va avviato prima di Home Assistant."""

async def test_consumi_per_l_ai(hass, casa):
    from homeassistant.components.recorder.statistics import async_add_external_statistics
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done
    e = await installa(hass)
    await opzioni(hass, e, "consumi", {C_STAT_LUCE: "contatore:energia"})
    giorno = dt_util.start_of_local_day()
    async_add_external_statistics(
        hass,
        {"source": "contatore", "statistic_id": "contatore:energia", "name": "x", "unit_of_measurement": "kWh", "unit_class": "energy", "has_sum": True, "mean_type": 0},
        [{"start": giorno - timedelta(days=n), "sum": 100 - 12 * n} for n in (3, 2, 1)],
    )
    await async_wait_recording_done(hass)
    r = await e.runtime_data._luce_recente()
    assert [x["kWh"] for x in r][-2:] == [12, 12] and r[-1]["giorno"] == (giorno - timedelta(days=1)).date().isoformat()
    assert "12,0 kWh" in await e.runtime_data.async_rispondi("quanta corrente ho usato ieri")
    assert "Prova con" in await e.runtime_data.async_rispondi("chi ha vinto")
