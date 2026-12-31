from dataclasses import replace
import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.estate import *
from custom_components.gino_il_braccino.motore import Memoria, Misure, Parametri
from .test_integrazione import casa, installa, opzioni, fv_reale, tempo, TH, C1, C2

P, PE, T0 = Parametri(caldaia_kw=12), ParametriEstate(), 1_000_000.0
M = Misure(prezzo_energia=.4, prezzo_gas_ora=1.5, fv=4000, consumo_base=400, potenza_clima=0)
A, B = Stanza("a", "Cucina", 1000, 28, 50), Stanza("b", "Camera", 1000, 25, 75)
def vai(stanze, m=M, mem=None, t=T0): return decidi_estate(stanze, m, P, PE, mem or Memoria(), t)

def test_caldo_e_umido():
    e, v = vai([A, B])
    assert v == {"a": "cool", "b": "dry"} and e.decisione == RAFFRESCA and e.costo_clima == 0
    assert "Cucina (28,0 °C" in e.motivo and "deumidifico Camera" in e.motivo
    assert vai([B])[0].decisione == DEUMIDIFICA
def test_senza_sole_niente():
    for m in (replace(M, fv=0), replace(M, fv=1400), replace(M, consumo_base=3500), replace(M, fv=0, soc=40), replace(M, fv=1400, soc=100)):
        e, v = vai([A, B], m); assert set(v.values()) == {"off"} and e.decisione == ATTESA
def test_sole_per_uno_solo():
    _, v = vai([B, A], replace(M, fv=1900)); assert v == {"a": "cool", "b": "off"}
def test_soglie_e_isteresi():
    assert vai([replace(A, temperatura=25.9)])[0].decisione == BENE
    mem = Memoria(stanze={"a": ["cool", T0 - 9999]})
    assert vai([replace(A, temperatura=25.5)], mem=mem)[1] == {"a": "cool"}
    assert vai([replace(A, temperatura=25)], mem=mem)[1] == {"a": "off"}
    mem = Memoria(stanze={"b": ["dry", T0 - 9999]})
    assert vai([replace(B, umidita=62)], mem=mem)[1] == {"b": "dry"}
    assert vai([replace(B, umidita=60)], mem=mem)[1] == {"b": "off"}
    assert vai([replace(B, temperatura=20)])[1] == {"b": "off"}  # farebbe freddo
def test_modi_e_dati_mancanti():
    assert vai([replace(B, modi=("off", "cool"))])[1] == {"b": "off"}
    assert vai([replace(B, umidita=None)])[1] == {"b": "off"}
    assert "Non conosco" in vai([replace(A, temperatura=None, umidita=None)])[0].motivo
    assert vai([replace(B, temperatura=None)])[1] == {"b": "dry"}
    assert vai([])[0].decisione == BENE
def test_tempo_minimo_e_limite():
    mem = Memoria(stanze={"a": ["cool", T0]}); buio = replace(M, fv=0)
    e, v = vai([A], buio, mem, T0 + 600); assert v == {"a": "cool"} and "Tengo acceso" in e.motivo
    assert vai([A], replace(buio, consumo_base=2500), mem, T0 + 700)[1] == {"a": "off"}
    assert vai([A], M, mem, T0 + 800)[0].decisione == ATTESA  # spento da poco
    assert vai([A], M, mem, T0 + 9999)[1] == {"a": "cool"}
    persa = replace(A, temperatura=None, umidita=None, persa=True)
    assert vai([persa], M, mem, T0 + 99999)[1] == {"a": "cool"}
def test_a_mano():
    e, v = vai([replace(A, a_mano=True), B]); assert v == {"b": "dry"} and "Non tocco Cucina" in e.motivo
def test_stagione():
    assert stagione(INVERNO, 19.9, 20, 7) == INVERNO and stagione(INVERNO, 20, 20, 1) == ESTATE
    assert stagione(ESTATE, 17, 20, 1) == ESTATE and stagione(ESTATE, 16, 20, 7) == INVERNO
    assert stagione(INVERNO, None, 20, 7) == ESTATE and stagione(ESTATE, None, 20, 12) == INVERNO
    m = 24.0
    for _ in range(8 * 60): m = media_esterna(m, 15, 60)
    assert 20 < m < 22

# ---------- in Home Assistant ----------
def aria(hass, c, **k): hass.states.async_set(c, hass.states.get(c).state, {**hass.states.get(c).attributes, **k})
def sole(hass, kw): hass.states.async_set("sensor.fv", str(kw), {"unit_of_measurement": "kW"})
def st(hass, c): return hass.states.get(c).state

async def estate(hass, casa, simula=False):
    e = await installa(hass); await fv_reale(hass, e); g = e.runtime_data
    for c in (C1, C2): aria(hass, c, hvac_modes=["off", "cool", "dry", "heat"])
    aria(hass, C1, current_temperature=28, current_humidity=50); aria(hass, C2, current_temperature=25, current_humidity=75)
    await g.async_stagione("estate")
    if simula: await g.async_simula(True)
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh()
    return e, g

async def giro(hass, g, sec):
    tempo(hass, g, sec); g.pause = {k: v - sec for k, v in g.pause.items()}
    for v in g.memoria.stanze.values(): v[1] -= sec
    await g.async_refresh()

async def test_ciclo_estivo(hass, casa):
    e, g = await estate(hass, casa)
    assert casa == [(C1, "cool"), (C1, 25), (C2, "dry")] and st(hass, TH) == "heat"
    await giro(hass, g, 60); assert len(casa) == 3 and not g.avvisi
    sole(hass, 0); hass.states.async_set("sensor.soc", "15"); await giro(hass, g, 4000)
    assert st(hass, C1) == st(hass, C2) == "off" and st(hass, TH) == "heat"
    assert all(c[0] != TH for c in casa) and g.risparmio_totale == 0

async def test_non_tocca_quelli_a_mano(hass, casa):
    e = await installa(hass); hass.states.async_set(C1, "cool", {**hass.states.get(C1).attributes, "hvac_action": "cooling", "current_temperature": 20})
    await fv_reale(hass, e); g = e.runtime_data; await g.async_stagione("estate"); sole(hass, 0)
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh()
    assert st(hass, C1) == "cool" and casa == [] and g.stanze[0].a_mano
    assert g.misure.consumo_base == 400
    await g.async_modalita(MOD_SPENTO); assert st(hass, C1) == "cool"

async def test_cambio_a_mano_pausa_solo_quello(hass, casa):
    e, g = await estate(hass, casa); await giro(hass, g, 60)
    hass.states.async_set(C1, "off", hass.states.get(C1).attributes); n = len(casa)
    await giro(hass, g, 60); assert len(casa) == n and C1 in g.pause and st(hass, C2) == "dry" and not g.in_pausa
    sole(hass, 0); hass.states.async_set("sensor.soc", "15"); await giro(hass, g, 4000); assert st(hass, C2) == "off"
    sole(hass, 5); await giro(hass, g, 4000); assert st(hass, C1) == "cool"
    # Il modo cambiato a mano resta anche senza sole e dopo la pausa
    await giro(hass, g, 60); hass.states.async_set(C1, "fan_only", hass.states.get(C1).attributes)
    sole(hass, 0); hass.states.async_set("sensor.soc", "15"); await giro(hass, g, 60); await giro(hass, g, 9000); assert st(hass, C1) == "fan_only"

@pytest.mark.parametrize("come", ["modalita", "disattiva", "rimuovi", "inverno", "simula"])
async def test_lascia_spento(hass, casa, come):
    e, g = await estate(hass, casa); await giro(hass, g, 60); assert st(hass, C1) == "cool"
    if come == "modalita": await g.async_modalita(MOD_CONSIGLIA)
    elif come == "inverno": sole(hass, 0); hass.states.async_set("sensor.soc", "15"); hass.states.async_set("sensor.soc", "10"); await g.async_stagione("inverno")
    elif come == "simula": await g.async_simula(True)
    elif come == "disattiva": await hass.config_entries.async_set_disabled_by(e.entry_id, ConfigEntryDisabler.USER)
    else: await hass.config_entries.async_remove(e.entry_id)
    await hass.async_block_till_done()
    assert st(hass, C1) == st(hass, C2) == "off" and st(hass, TH) == "heat"

async def test_dall_inverno_all_estate(hass, casa):
    e = await installa(hass); await fv_reale(hass, e); g = e.runtime_data
    await g.async_modalita(MOD_AUTOMATICO); tempo(hass, g, 4000); await g.async_refresh(); await giro(hass, g, 60)
    assert st(hass, TH) == "off" and st(hass, C1) == "heat"
    await g.async_stagione("estate"); assert st(hass, TH) == "heat" and st(hass, C1) == "off"
    await giro(hass, g, 200); hass.states.async_set(TH, "off", hass.states.get(TH).attributes)
    await giro(hass, g, 200); await giro(hass, g, 200); assert st(hass, TH) == "off"  # d'estate non lo riguarda

async def test_simulata_non_comanda(hass, casa):
    e, g = await estate(hass, casa, simula=True)
    assert casa == [] and g.data.decisione == RAFFRESCA and g.stanze[0].temperatura == 28
    await g.async_valore("temperatura", 24); assert g.data.decisione == DEUMIDIFICA
    await g.async_valore("umidita", 50); assert g.data.decisione == BENE

async def test_automatica_e_ricarica(hass, casa):
    e = await installa(hass); g = e.runtime_data
    assert g.stagione == AUTOMATICA and not g.estate
    hass.states.async_set("weather.casa", "sunny", {"temperature": 27}); g.media_quando -= 10 * 86400
    await g.async_refresh(); assert g.estate
    await hass.config_entries.async_reload(e.entry_id); await hass.async_block_till_done()
    assert e.runtime_data.estate and e.runtime_data.media_esterna > 26

async def test_sensori_di_stanza(hass, casa):
    e = await installa(hass)
    hass.states.async_set("sensor.t", "30"); hass.states.async_set("sensor.u", "80")
    sid = next(i for i, s in e.subentries.items() if s.data.get(S_ENTITA) == C1)
    async def scegli(prima):
        r = await hass.config_entries.subentries.async_init((e.entry_id, SUB_CLIMA), context={"source": "reconfigure", "subentry_id": sid})
        r = await hass.config_entries.subentries.async_configure(r["flow_id"], {S_ENTITA: C1, S_WATT: 1000, S_TEMP: "sensor.t", S_UMIDITA: "sensor.u", S_PREVALE: prima})
        assert r["type"] == "abort", r; await hass.async_block_till_done()
        g = e.runtime_data; await g.async_simula(False); await g.async_stagione("estate"); s = g.stanze[0]; return s.temperatura, s.umidita
    assert await scegli(False) == (19, 80)  # il clima dà la temperatura ma non l'umidità
    assert await scegli(True) == (30, 80)

async def test_domande_estive(hass, casa):
    e, g = await estate(hass, casa)
    for d, x in (("che umidità c'è", "75%"), ("che temperatura c'è", "28,0"), ("fa troppo caldo?", "28,0"), ("quanto costa scaldare adesso?", "estate"), ("perché?", "sole"), ("come va?", ""), ("come posso risparmiare?", ""), ("conviene la lavatrice?", "2600 W")):
        r = await g.async_rispondi(d); assert x in r and "Prova con" not in r, r

async def test_soglie_sbagliate(hass, casa):
    e = await installa(hass)
    r = await opzioni(hass, e, "estate", {C_TEMP_MAX: 25, C_TEMP_ESTATE: 25, C_UMIDITA_MAX: 65, C_SOLE_MIN: 1500, C_ESTATE_DA: 20, C_NOTTE_ESTATE: True})
    assert r["errors"] == {C_TEMP_ESTATE: "soglie_estate"}

async def test_archivio_leggibile_dalla_0_5(hass, casa):
    """La 0.5.0 fa Memoria(**memoria) con tre campi: uno in più e Gino non parte."""
    e, g = await estate(hass, casa); d = g.stato_da_salvare()
    assert set(d["memoria"]) == {"decisione", "dal", "blocco_comfort"} and d["memoria_stanze"][C1][0] == "cool"
    await hass.config_entries.async_reload(e.entry_id); await hass.async_block_till_done()
    assert e.runtime_data.memoria.stanze[C1][0] == "cool"
    # Archivio della 0.6.0, con le stanze dentro la memoria, e di una versione futura
    s = e.runtime_data.stato_da_salvare(); s["memoria"] |= {"stanze": s.pop("memoria_stanze"), "novita": 1}
    await e.runtime_data._store.async_save(s); await e.runtime_data.async_carica()
    assert e.runtime_data.memoria.stanze[C1][0] == "cool"
