from datetime import timedelta
import pytest
from homeassistant.components import conversation
from homeassistant.core import Context, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.voce import a_voce, domanda_per_gino, ora_di_silenzio, DOMANDA_BREVE
from .test_integrazione import casa, installa, opzioni, fv_reale, pronto, tempo, TH, C1

def test_testi():
    assert a_voce("clima 0,80 €/h, 95% e 2000 W, 0,40 €/kWh") == "clima 0,80 euro l'ora, 95 per cento e 2000 watt, 0,40 euro al chilowattora"
    assert domanda_per_gino("Sento Gino", "") == DOMANDA_BREVE
    assert domanda_per_gino("Richiesta", "chiedi a Gino se conviene la lavatrice.") == "se conviene la lavatrice"
    assert domanda_per_gino("Spegni la cucina.", None) is None and domanda_per_gino("chiama Gino") is None
    assert domanda_per_gino("originotto") is None

def test_silenzio(freezer):
    o = {C_SILENZIO_DA: "22:00:00", C_SILENZIO_A: "08:00:00"}
    freezer.move_to(dt_util.now().replace(hour=23)); assert ora_di_silenzio(o)
    freezer.move_to(dt_util.now().replace(hour=7)); assert ora_di_silenzio(o)
    freezer.move_to(dt_util.now().replace(hour=12)); assert not ora_di_silenzio(o)

async def test_interruttore(hass, casa):
    e, g = await pronto(hass)
    eid = er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{e.entry_id}_acceso")
    assert hass.states.get(eid).state == "on" and hass.states.get(TH).state == "off"
    await hass.services.async_call("switch", "turn_off", {"entity_id": eid}, blocking=True)
    assert g.modalita == MOD_SPENTO and hass.states.get(eid).state == "off"
    assert hass.states.get(TH).state == "heat" and hass.states.get(C1).state == "off"
    await hass.config_entries.async_reload(e.entry_id); await hass.async_block_till_done()
    await hass.services.async_call("switch", "turn_on", {"entity_id": eid}, blocking=True)
    assert e.runtime_data.modalita == MOD_AUTOMATICO

async def test_conversazione(hass, casa):
    e = await installa(hass)
    eid = er.async_get(hass).async_get_entity_id("conversation", DOMAIN, f"{e.entry_id}_conversazione")
    r = await conversation.async_converse(hass, "come va?", None, Context(), agent_id=eid)
    assert "€" not in r.response.speech["plain"]["speech"] and "simulat" in r.response.speech["plain"]["speech"]
    # Se per sbaglio Gino sceglie sé stesso non va in ciclo
    await opzioni(hass, e, "voce", {C_AI: eid, C_AI_AUTO: False})
    with pytest.raises(HomeAssistantError): await e.runtime_data.async_chiedi("?")
    r = await conversation.async_converse(hass, "come va?", None, Context(), agent_id=eid)
    assert "simulat" in r.response.speech["plain"]["speech"]

async def test_alexa(hass, casa):
    x = MockConfigEntry(domain="alexa_devices"); x.add_to_hass(hass)
    d = dr.async_get(hass).async_get_or_create(config_entry_id=x.entry_id, identifiers={("alexa_devices", "S1")})
    reg = er.async_get(hass)
    ev = reg.async_get_or_create("event", "alexa_devices", "S1-voice_event", device_id=d.id, config_entry=x).entity_id
    reg.async_get_or_create("notify", "alexa_devices", "S1-announce", device_id=d.id, config_entry=x)
    parla = reg.async_get_or_create("notify", "alexa_devices", "S1-speak", device_id=d.id, config_entry=x).entity_id
    e = await installa(hass)
    r = await opzioni(hass, e, "alexa", {C_ECHO_ASCOLTO: [ev], C_PARLA_CAMBIO: True, C_SILENZIO_DA: "00:00:00", C_SILENZIO_A: "00:00:00"})
    assert r["errors"] == {C_ECHO: "serve_echo"}
    r = await opzioni(hass, e, "alexa", {C_ECHO_ASCOLTO: [ev], C_ECHO: ["notify.altro"], C_PARLA_CAMBIO: True, C_SILENZIO_DA: "00:00:00", C_SILENZIO_A: "00:00:00"})
    assert r["type"] == "create_entry"
    detti = async_mock_service(hass, "notify", "send_message")
    ms = [0]
    async def frase(testo, quando=None):
        ms[0] += 1
        q = quando or dt_util.utcnow() + timedelta(milliseconds=ms[0])
        hass.states.async_set(ev, q.isoformat(timespec="milliseconds"), {"voice_command": "Richiesta", "voice_reply": testo})
        await hass.async_block_till_done(wait_background_tasks=True)
    await frase("Sento Gino", dt_util.utcnow() - timedelta(hours=1)); assert not detti
    await frase("Spegni la cucina."); assert not detti
    await frase("Sento Gino"); assert len(detti) == 1 and detti[0].data["entity_id"] == [parla]
    assert "€" not in detti[0].data["message"]
    await frase("Sento Gino"); assert len(detti) == 1  # ripetizione
    # Avviso spontaneo solo con dati veri
    g = e.runtime_data; await g.async_valore("fv", 0); await g.async_valore("soc", 5)
    await hass.async_block_till_done(wait_background_tasks=True); assert len(detti) == 1
    await fv_reale(hass, e); g = e.runtime_data
    await hass.async_block_till_done(wait_background_tasks=True); n = len(detti)
    hass.states.async_set("sensor.fv", "0", {"unit_of_measurement": "kW"}); hass.states.async_set("sensor.soc", "15")
    tempo(hass, g, 4000); await g.async_refresh(); await hass.async_block_till_done(wait_background_tasks=True)
    assert len(detti) == n + 1 and detti[-1].data["entity_id"] == ["notify.altro"] and detti[-1].data["message"].startswith("Sono Gino")
