import pytest
from homeassistant.helpers import issue_registry
from homeassistant.setup import async_setup_component
from homeassistant.components import frontend
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.config_flow import PASSI
from .test_integrazione import casa, installa, fv_reale, C1

async def test_pagina(hass, casa, hass_ws_client, hass_client):
    e = await installa(hass)
    p = hass.data[frontend.DATA_PANELS]["gino"]
    url = p.config["_panel_custom"]["module_url"]
    assert url == "/gino_il_braccino_www/0.7.1/gino-pagina.js"
    c = await hass_client()
    for f in ("gino-pagina.js", "gino-voce.js", "guida.md"):
        assert (await c.get(f"/gino_il_braccino_www/0.7.1/{f}")).status == 200
    ws = await hass_ws_client(hass)
    async def chiedi(**k):
        await ws.send_json_auto_id(k); return await ws.receive_json()
    s = (await chiedi(type=f"{DOMAIN}/stato"))["result"]
    for k in "decisione motivo commento surplus autoconsumo costo_clima costo_gas risparmio_ora risparmio_oggi risparmio_totale acceso modalita obiettivo simula sim_fv sim_casa sim_soc sim_temperatura sim_umidita stagione".split():
        assert hass.states.get(s["entita"][k]), k
    assert s["elettrodomestici"] == [] and s["potenze"] == {} and "running" in s["stati_attivi"]
    assert s["ore_caldaia"] is None and s["ai"] is False
    r = (await chiedi(type=f"{DOMAIN}/impostazioni", lingua="it"))["result"]
    assert [x["passo"] for x in r["schede"]] == list(PASSI)
    for x in r["schede"]:
        for k in x["campi"]: assert k["nome"] != k["chiave"], k
        # Rimandare gli stessi valori deve funzionare
        dati = {k["chiave"]: k["valore"] for k in x["campi"] if k["valore"] is not None}
        z = await chiedi(type=f"{DOMAIN}/salva", passo=x["passo"], dati=dati)
        assert z["success"], z
        await hass.async_block_till_done()
    base = {k: e.options[k] for k in PASSI["regole"]}
    z = await chiedi(type=f"{DOMAIN}/salva", passo="regole", dati={**base, C_STRATEGIA: "risparmio"})
    assert z["success"]; await hass.async_block_till_done()
    assert e.options[C_STRATEGIA] == "risparmio" and e.runtime_data.par.solo_autoconsumo is False
    z = await chiedi(type=f"{DOMAIN}/salva", passo="regole", dati={**base, C_STRATEGIA: "boh"})
    assert z["error"]["code"] == "non_valido"
    fv = {k: e.options[k] for k in PASSI["fotovoltaico"] if k in e.options}
    z = await chiedi(type=f"{DOMAIN}/salva", passo="fotovoltaico", dati={**fv, C_SOC_MIN: 90, C_SOC_PIENA: 20})
    assert "carica minima" in z["error"]["message"]
    assert "gino" in hass.data[frontend.DATA_PANELS]
    await hass.config_entries.async_remove(e.entry_id); await hass.async_block_till_done()
    assert "gino" not in hass.data[frontend.DATA_PANELS]

async def test_solo_admin(hass, casa, hass_ws_client, hass_read_only_access_token):
    await installa(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/salva", "passo": "voce", "dati": {}})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"
    await ws.send_json_auto_id({"type": f"{DOMAIN}/stato"})
    assert (await ws.receive_json())["success"]


async def test_barra_laterale(hass, casa):
    from homeassistant.helpers import device_registry as dr
    from .test_integrazione import opzioni
    e = await installa(hass); pannelli = hass.data[frontend.DATA_PANELS]
    assert pannelli["gino"].show_in_sidebar
    await opzioni(hass, e, "pagina", {C_BARRA: False})
    assert not pannelli["gino"].show_in_sidebar and pannelli["gino"].config["_panel_custom"]["module_url"]
    await opzioni(hass, e, "pagina", {C_BARRA: True})
    assert pannelli["gino"].show_in_sidebar
    d = dr.async_entries_for_config_entry(dr.async_get(hass), e.entry_id)[0]
    assert d.configuration_url == "homeassistant://gino"


def test_niente_await_fuori_dalle_funzioni():
    """Con un await in cima al modulo Home Assistant apre una pagina vuota."""
    from pathlib import Path
    import custom_components.gino_il_braccino as g
    js = (Path(g.__file__).parent / "www" / "gino-pagina.js").read_text()
    assert not [r for r in js.splitlines() if r[:1].strip() and "await " in r and not r.startswith("//")]
