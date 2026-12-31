import time
import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import SupportsResponse
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_mock_service, async_fire_time_changed
from custom_components.gino_il_braccino.const import *
from homeassistant.helpers import entity_registry as er

TH, C1, C2 = "climate.termostato", "climate.soggiorno", "climate.camera"

@pytest.fixture
async def casa(hass):
    assert await async_setup_component(hass, "homeassistant", {})  # serve a conversation
    chiamate = []
    A = dict(min_temp=16, max_temp=30, target_temp_step=0.5)
    hass.states.async_set(TH, "heat", {"current_temperature": 19.8, "temperature": 19.5, **A})
    for c in (C1, C2): hass.states.async_set(c, "off", {"current_temperature": 19, "hvac_action": "off", **A})
    hass.states.async_set("input_number.luce", "0.4", {"unit_of_measurement": "€/kWh"})
    hass.states.async_set("input_number.gas", "1.5", {"unit_of_measurement": "€/h"})
    hass.states.async_set("weather.casa", "sunny", {"temperature": 9.0})
    for k, v in (("fv", 5), ("consumo", 0.4)): hass.states.async_set(f"sensor.{k}", str(v), {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.soc", "95", {"unit_of_measurement": "%"})
    hass.rotti = set()
    async def modo(call):
        e, m = call.data["entity_id"], call.data["hvac_mode"]
        e = e if isinstance(e, str) else e[0]
        chiamate.append((e, m))
        if e in hass.rotti: return
        s = hass.states.get(e)
        hass.states.async_set(e, m, {**s.attributes, "hvac_action": "heating" if m == "heat" else "off"})
    async def temp(call): chiamate.append((call.data["entity_id"], call.data["temperature"]))
    hass.services.async_register("climate", "set_hvac_mode", modo)
    hass.services.async_register("climate", "set_temperature", temp)
    return chiamate

async def installa(hass):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "form"
    sugg = {k.schema: (k.description or {}).get("suggested_value") for k in r["data_schema"].schema}
    assert sugg[C_PREZZO_GAS] == "input_number.gas"
    base = {C_TERMOSTATO: TH, C_PREZZO_ENERGIA: sugg[C_PREZZO_ENERGIA], C_PREZZO_GAS: sugg[C_PREZZO_GAS], C_CALDAIA_KW: 12, C_ESTERNA: "weather.casa"}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**base, C_CLIMATIZZATORI: [TH]})
    assert r["errors"]
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**base, C_CLIMATIZZATORI: [C1, C2]})
    assert r["type"] == "create_entry"
    await hass.async_block_till_done()
    return r["result"]

async def opzioni(hass, e, passo, dati):
    r = await hass.config_entries.options.async_init(e.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": passo})
    r = await hass.config_entries.options.async_configure(r["flow_id"], dati)
    await hass.async_block_till_done()
    return r

async def fv_reale(hass, e):
    r = await opzioni(hass, e, "fotovoltaico", {C_FV: "sensor.fv", C_CASA: "sensor.consumo", C_SOC: "sensor.soc", C_RETE_INV: False, C_BATT_INV: False, C_SOC_MIN: 20, C_SOC_PIENA: 90, C_SCARICA_MAX: 3000, C_CARICA_MAX: 3000})
    assert r["type"] == "create_entry", r
    await e.runtime_data.async_simula(False)

def tempo(hass, g, sec):
    """Fa passare il tempo spostando indietro la memoria."""
    g._avvio -= sec; g.memoria.dal -= sec; g._ultimo -= sec
    for a in g.attesi.values(): a["quando"] -= sec
    if g.pausa_fino: g.pausa_fino -= sec
    from collections import deque
    g._campioni = deque((t - sec, *r) for t, *r in g._campioni)

async def test_simulazione_non_comanda(hass, casa):
    e = await installa(hass); g = e.runtime_data
    assert len(e.subentries) == 2 and g.obiettivo == 19.5 and g.simula
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh()
    assert g.data.decisione == "climatizzatori" and casa == []
    eid = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{e.entry_id}_decisione")
    assert hass.states.get(eid).state == "climatizzatori"

async def test_consiglia_non_comanda(hass, casa):
    e = await installa(hass); await fv_reale(hass, e); g = e.runtime_data
    tempo(hass, g, 4000); await g.async_refresh()
    assert g.data.decisione == "climatizzatori" and casa == []

async def pronto(hass):
    e = await installa(hass); await fv_reale(hass, e); g = e.runtime_data
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh()
    return e, g

async def test_ciclo_completo(hass, casa):
    e, g = await pronto(hass)
    assert [c for c in casa if isinstance(c[1], str)] == [(C1, "heat"), (C2, "heat"), (TH, "off")]
    n = len(casa); tempo(hass, g, 60); await g.async_refresh()
    assert len(casa) == n and g.risparmio_totale > 0
    assert not g.in_pausa
    hass.states.async_set("sensor.fv", "0", {"unit_of_measurement": "kW"}); hass.states.async_set("sensor.soc", "15")
    tempo(hass, g, 4000); await g.async_refresh()
    assert hass.states.get(TH).state == "heat" and hass.states.get(C1).state == "off"

async def test_comando_a_mano(hass, casa):
    e, g = await pronto(hass); tempo(hass, g, 60); await g.async_refresh()
    hass.states.async_set(C1, "off", hass.states.get(C1).attributes); n = len(casa)
    await g.async_refresh(); assert g.in_pausa and len(casa) == n
    tempo(hass, g, 7300); await g.async_refresh()
    assert not g.in_pausa and (C1, "heat") in casa[n:]

async def test_tutti_i_clima_spenti_a_mano(hass, casa):
    e, g = await pronto(hass); tempo(hass, g, 60); await g.async_refresh()
    for c in (C1, C2): hass.states.async_set(c, "off", hass.states.get(c).attributes)
    await g.async_refresh()
    assert g.in_pausa and hass.states.get(TH).state == "heat"

async def test_freddo_batte_la_pausa(hass, casa):
    e, g = await pronto(hass); tempo(hass, g, 60); await g.async_refresh()
    hass.states.async_set(C1, "off", hass.states.get(C1).attributes); await g.async_refresh()
    assert g.in_pausa and hass.states.get(TH).state == "off"
    hass.states.async_set(TH, "off", {**hass.states.get(TH).attributes, "current_temperature": 16})
    g.memoria.dal -= 4000; await g.async_refresh()
    assert hass.states.get(TH).state == "heat"

async def test_eccezione_clima(hass, casa):
    from homeassistant.exceptions import HomeAssistantError
    async def guasto(call): raise HomeAssistantError("timeout")
    e = await installa(hass); await fv_reale(hass, e); g = e.runtime_data
    hass.services.async_register("climate", "set_hvac_mode", guasto)
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh()
    assert hass.states.get(TH).state == "heat" and g.last_update_success

async def test_clima_che_non_obbedisce(hass, casa):
    hass.rotti = {C1, C2}
    e, g = await pronto(hass)
    for _ in range(8):
        tempo(hass, g, 200); await g.async_refresh()
    assert any("non esegue" in a for a in g.avvisi)
    assert sum(1 for c in casa if c == (C1, "heat")) <= 4
    assert hass.states.get(TH).state == "heat"

@pytest.mark.parametrize("come", ["modalita", "disattiva", "rimuovi"])
async def test_non_lascia_al_freddo(hass, casa, come):
    e, g = await pronto(hass); assert hass.states.get(TH).state == "off"
    if come == "modalita": await g.async_modalita(MOD_CONSIGLIA)
    elif come == "disattiva": await hass.config_entries.async_set_disabled_by(e.entry_id, ConfigEntryDisabler.USER)
    else: await hass.config_entries.async_remove(e.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(TH).state == "heat" and hass.states.get(C1).state == "off"

async def test_ricarica_conserva(hass, casa):
    e, g = await pronto(hass); n = len(casa)
    await hass.config_entries.async_reload(e.entry_id); await hass.async_block_till_done()
    g = e.runtime_data; tempo(hass, g, 200); await g.async_refresh()
    assert g.modalita == MOD_AUTOMATICO and len(casa) == n and not g.in_pausa

async def test_sensori_persi(hass, casa):
    e, g = await pronto(hass)
    for x in ("fv", "consumo", "soc"): hass.states.async_set(f"sensor.{x}", "unavailable")
    tempo(hass, g, 4000); await g.async_refresh()
    assert hass.states.get(TH).state == "heat" and g.avvisi

async def test_elettrodomestico_e_opzioni(hass, casa):
    e = await installa(hass); hass.states.async_set("sensor.asciugatrice", "running")
    r = await hass.config_entries.subentries.async_init((e.entry_id, SUB_ELETTRO), context={"source": "user"})
    r = await hass.config_entries.subentries.async_configure(r["flow_id"], {S_NOME: "Asciugatrice", S_ENTITA: "sensor.asciugatrice", S_WATT: 900})
    assert r["type"] == "create_entry"; await hass.async_block_till_done()
    g = e.runtime_data; assert g.attivi == ["Asciugatrice"]
    await g.async_simula(False); assert g.misure.consumo_base == 1200
    for passo in ("prezzi", "comfort", "regole", "voce"):
        from custom_components.gino_il_braccino.config_flow import PASSI
        v = {k: x for k in PASSI[passo] if (x := e.options.get(k)) is not None}
        r = await opzioni(hass, e, passo, v); assert r["type"] == "create_entry", (passo, r)
    sid = next(i for i, s in e.subentries.items() if s.subentry_type == SUB_CLIMA)
    r = await hass.config_entries.subentries.async_init((e.entry_id, SUB_CLIMA), context={"source": "reconfigure", "subentry_id": sid})
    r = await hass.config_entries.subentries.async_configure(r["flow_id"], {S_ENTITA: C1, S_WATT: 1500})
    assert r["type"] == "abort", r; await hass.async_block_till_done()
    assert e.runtime_data.misure.potenza_clima == 2500

async def test_ai(hass, casa):
    e = await installa(hass)
    r = await hass.services.async_call(DOMAIN, "chiedi", {"domanda": "?"}, blocking=True, return_response=True)
    assert "Prova con" in r["risposta"]
    hass.states.async_set("ai_task.claude", "unknown")
    await opzioni(hass, e, "voce", {C_AI: "ai_task.claude", C_AI_AUTO: False})
    ch = async_mock_service(hass, "ai_task", "generate_data", response={"data": "Spegni tutto!"}, supports_response=SupportsResponse.ONLY)
    r = await hass.services.async_call(DOMAIN, "chiedi", {"domanda": "chi ha vinto il campionato"}, blocking=True, return_response=True)
    assert r["risposta"] == "Spegni tutto!" and "simulato" in ch[0].data["instructions"]
    r = await hass.services.async_call(DOMAIN, "chiedi", {"domanda": "Gino, dimmi lo stato della casa."}, blocking=True, return_response=True)
    assert len(ch) == 1 and ("termosifoni" in r["risposta"] or "clima" in r["risposta"])
    await e.runtime_data.async_commenta(); assert e.runtime_data.commento

async def test_agente_di_conversazione(hass, casa):
    e = await installa(hass); hass.states.async_set("conversation.github_copilot", "unknown")
    await opzioni(hass, e, "voce", {C_AI: "conversation.github_copilot", C_AI_AUTO: False})
    def risp(tipo, testo): return {"response": {"response_type": tipo, "speech": {"plain": {"speech": testo}}}, "conversation_id": None}
    ch = async_mock_service(hass, "conversation", "process", response=risp("query_answer", "Ciao"), supports_response=SupportsResponse.OPTIONAL)
    assert await e.runtime_data.async_chiedi("?") == "Ciao"
    assert ch[0].data["agent_id"] == "conversation.github_copilot"
    from homeassistant.exceptions import HomeAssistantError
    async_mock_service(hass, "conversation", "process", response=risp("error", "no"), supports_response=SupportsResponse.OPTIONAL)
    with pytest.raises(HomeAssistantError): await e.runtime_data.async_chiedi("?")


async def test_simulazione_risponde_subito(hass, casa):
    e = await installa(hass); g = e.runtime_data
    assert g.data.decisione == "climatizzatori"
    await g.async_valore("soc", 10); await g.async_valore("fv", 0)
    assert g.data.decisione == "termosifoni" and "ancora" not in g.data.motivo
    await g.async_valore("fv", 5000)
    assert g.data.decisione == "climatizzatori" and casa == []

async def test_aggiorna_dalla_0_4(hass, casa):
    """Una configurazione della 0.4 tiene i suoi valori e ritrova il sensore che prima era sottinteso."""
    from types import MappingProxyType
    from homeassistant.config_entries import ConfigSubentryData
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    vecchie = {k: v for k, v in DEFAULTS.items()} | {C_TERMOSTATO: TH, C_PREZZO_ENERGIA: "input_number.luce", C_PREZZO_GAS: "input_number.gas", C_CALDAIA_KW: 11, C_LIMITE: 5000, C_COP_7: 4.1}
    hass.states.async_set("sensor.ore_caldaia_accesa_oggi", "2")
    e = MockConfigEntry(domain=DOMAIN, version=1, minor_version=1, options=vecchie, subentries_data=[
        ConfigSubentryData(data=MappingProxyType({S_ENTITA: C1, S_WATT: 1000}), subentry_type=SUB_CLIMA, title="x", unique_id=C1)])
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id); await hass.async_block_till_done()
    g = e.runtime_data
    assert e.minor_version == 2 and g.par.caldaia_kw == 11 and g.par.limite_potenza == 5000 and g.par.cop_7 == 4.1
    assert g.ore_caldaia() == 2 and len(g.clima) == 1
    # Chi aveva già scelto altri valori li tiene
    hass.config_entries.async_update_entry(e, options={**e.options, C_LIMITE: 6000, C_ORE_CALDAIA: "sensor.altro"}, minor_version=1)
    await hass.config_entries.async_reload(e.entry_id); await hass.async_block_till_done()
    assert e.options[C_LIMITE] == 6000 and e.options[C_ORE_CALDAIA] == "sensor.altro"


async def test_meteo(hass, casa):
    from datetime import timedelta
    from homeassistant.util import dt as dt_util
    e = await installa(hass); g = e.runtime_data
    assert g.meteo().entity_id == "weather.casa"
    hass.states.async_set("weather.altro", "fog", {"temperature": 3.0})
    g.opt = {**g.opt, C_METEO: "weather.altro"}
    assert "nebbia" in await g.async_rispondi("che tempo fa")  # senza il servizio delle previsioni
    async def prev(call):
        d = dt_util.now() + timedelta(days=1)
        return {call.data["entity_id"]: {"forecast": [{"datetime": d.isoformat(), "condition": "snowy", "temperature": 1}]}}
    hass.services.async_register("weather", "get_forecasts", prev, supports_response=SupportsResponse.ONLY)
    assert "Domani: neve" in await g.async_rispondi("che tempo farà domani")
    hass.states.async_set("weather.altro", "unavailable")
    assert g.meteo().entity_id == "weather.casa"
