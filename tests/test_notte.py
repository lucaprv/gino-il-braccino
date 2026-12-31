from dataclasses import replace
from datetime import datetime, timezone
import pytest
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.estate import *
from custom_components.gino_il_braccino.motore import *
from .test_integrazione import casa, installa, opzioni, fv_reale, C1

P = Parametri(caldaia_kw=7, capacita=10)
# 10 ore al sole, 300 W di casa: servono 3 kWh. Utili = (soc-20)% di 10 kWh, per 0,9
N = Misure(prezzo_energia=.4, prezzo_gas_ora=1.5, fv=0, consumo_base=300, potenza_clima=1000, soc=90, esterna=7, minima_protetta=20, ore_al_sole=10)
T0 = 1_000_000.0
A = Stanza("a", "Cucina", 1000, 28, 50)
def inv(m, p=P, mem=None, t=T0): return decidi(m, p, mem or Memoria(), t)
def est(m, p=P, pe=ParametriEstate(), mem=None, t=T0): return decidi_estate([A], m, p, pe, mem or Memoria(), t)

def test_conto():
    u, s = notte(N, P); assert u == pytest.approx(6.3) and s == pytest.approx(3)
    assert notte(replace(N, fv=100), P) is None and notte(N, replace(P, capacita=None)) is None
def test_inverno_al_buio():
    e = inv(N); assert e.decisione == CLIMATIZZATORI and "6,3 kWh" in e.motivo and e.da_rete == 0
    # 60%: 3,6 utili. Non avanza un'ora di clima: non parte, ma chi è acceso continua
    m = replace(N, soc=60); e = inv(m); assert e.decisione == TERMOSIFONI and "È buio" in e.motivo
    assert inv(m, mem=Memoria(CLIMATIZZATORI, T0 - 9999)).decisione == CLIMATIZZATORI
    # la casa consuma di più: spegne anche chi è acceso
    assert inv(replace(m, consumo_medio=500), mem=Memoria(CLIMATIZZATORI, T0 - 9999)).decisione == TERMOSIFONI
    # all'alba manca poco: basta anche meno batteria
    assert inv(replace(m, ore_al_sole=1)).decisione == CLIMATIZZATORI
def test_riserva():
    for capacita in (None, 100):
        p = replace(P, capacita=capacita)
        assert inv(replace(N, soc=51), p).decisione == CLIMATIZZATORI
        e = inv(replace(N, soc=49), p); assert e.decisione == TERMOSIFONI and "dal 50%" in e.motivo
        mem = lambda: Memoria(CLIMATIZZATORI, T0 - 9999)
        assert inv(replace(N, soc=46), p, mem()).decisione == CLIMATIZZATORI
        assert inv(replace(N, soc=44), p, mem()).decisione == TERMOSIFONI
    # di giorno il sole vale anche con la batteria scarica
    assert inv(replace(N, fv=1500, soc=10)).decisione == CLIMATIZZATORI
    assert inv(replace(N, fv=800, soc=40)).decisione == TERMOSIFONI
    assert inv(replace(N, fv=800, soc=80)).decisione == CLIMATIZZATORI
def test_estate():
    e, v = est(N); assert v == {"a": "cool"} and "È buio" in e.motivo and e.da_batteria == 1000
    e, v = est(N, pe=ParametriEstate(notte=False)); assert v == {"a": "off"} and "di notte non uso" in e.motivo
    e, v = est(replace(N, soc=60)); assert e.decisione == ATTESA and "3,6 kWh" in e.motivo
    e, v = est(replace(N, soc=None)); assert v == {"a": "off"} and "batteria non c'è" in e.motivo
    # di giorno la batteria aiuta il sole, se è carica
    g = replace(N, fv=1600, consumo_base=1000)
    e, v = est(g); assert v == {"a": "cool"} and "400 W li mette la batteria" in e.motivo
    e, v = est(replace(g, soc=40)); assert v == {"a": "off"} and "40%" in e.motivo

async def test_ore_e_opzioni(hass, casa, freezer):
    await hass.config.async_update(latitude=42.0, longitude=12.5, time_zone="Europe/Rome")
    e = await installa(hass); await fv_reale(hass, e)
    for quando, da, a in ((22, 10, 12.5), (7, 1, 2.5), (12, 19, 22)):  # ora UTC, alba verso le 6:35
        freezer.move_to(datetime(2026, 12, 31, quando, tzinfo=timezone.utc))
        assert da < e.runtime_data._ore_al_sole() < a or quando == 7 and 0 < e.runtime_data._ore_al_sole() < 1.5
    assert C_CAPACITA not in e.options and e.runtime_data.par.riserva_clima == 50
    v = {C_RETE_INV: False, C_BATT_INV: False, C_SOC_MIN: 20, C_SOC_PIENA: 90, C_SCARICA_MAX: 3000, C_CARICA_MAX: 3000}
    await opzioni(hass, e, "fotovoltaico", {**v, C_FV: "sensor.fv", C_SOC: "sensor.soc", C_CAPACITA: 10, C_RISERVA: 40})
    hass.states.async_set("sensor.fv", "0", {"unit_of_measurement": "kW"}); g = e.runtime_data; g._campioni.clear()
    await g.async_refresh()
    assert g.misure.buio and g.conto_notte()["batteria_utile_kWh"] == 6.8 and g.riassunto()["buio"]
    r = await g.async_rispondi("la batteria basta fino a domattina?"); assert "6,8 kWh" in r, r
    g._casa_media = 100.0; g._casa_quando -= 600; await g.async_refresh()
    assert 100 < g._casa_media < 150  # una lavatrice breve non cambia la notte
