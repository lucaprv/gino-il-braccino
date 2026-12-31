from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from types import SimpleNamespace as NS
import pytest
from homeassistant.util import dt as dt_util
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.domande import async_risposta, non_capito
from custom_components.gino_il_braccino.motore import Misure, Parametri, conti

# Il fuso delle prove: al momento dell'import Home Assistant è ancora in UTC
OGGI = datetime.now(ZoneInfo("US/Pacific")).date()
def g(n): return OGGI - timedelta(days=n)

def gino(**k):
    m = Misure(**{**dict(prezzo_energia=.4, prezzo_gas_ora=1.5, fv=0, consumo_base=400, potenza_clima=2000, soc=None, esterna=8.0, minima_protetta=19.6), **k.pop("m", {})})
    e = conti(m, Parametri(caldaia_kw=7, limite_potenza=4500)); e.motivo = "MOTIVO."
    async def luce(da): return {x: v for x, v in k.get("luce_", {g(3): 10.0, g(2): 12.0}).items() if x >= da}
    async def caldaia(da): return {x: v for x, v in {g(2): 4.0, g(1): 6.0}.items() if x >= da}
    base = dict(misure=m, data=e, par=Parametri(caldaia_kw=7, limite_potenza=4500), simula=False, opt={C_FV: "x"}, elettro=[{S_NOME: "Asciugatrice", S_WATT: 1000}], attivi=[],
        modalita="consiglia", comanda=False, in_pausa=False, risparmio_oggi=0, risparmio_totale=0, dette={},
        ore_caldaia=lambda: 2.0, estate=False, stanze=[], umidita=lambda: [("Camera", 55.0)], async_luce=luce, async_caldaia=caldaia)
    return NS(**{**base, **{a: b for a, b in k.items() if a != "luce_"}})

@pytest.mark.parametrize("domanda,attesi,k", [
    ("Come stanno andando i consumi in casa?", ["termosifoni"], {}),
    ("conviene fare la lavatrice adesso?", ["aspetta il sole", "1500 W", "0,60"], {}),
    ("posso accendere l'asciugatrice?", ["momento giusto", "2600 W"], {"m": {"fv": 3000}}),
    ("è il momento per la lavatrice", ["80%"], {"m": {"soc": 80}}),
    ("conviene la lavatrice", ["non c'è ancora", "0,60"], {"opt": {}}),
    ("conviene l'asciugatrice", ["già in funzione"], {"attivi": ["Asciugatrice"]}),
    ("posso accendere la lavatrice", ["limite di 4,5"], {"m": {"consumo_base": 4000}}),
    ("conviene la lavatrice", ["simulat"], {"simula": True, "opt": {}}),
    ("Quanto ho consumato ieri?", ["non è ancora arrivato", "12,0 kWh", "Ieri la caldaia", "6,0 ore", "9,00"], {}),
    ("quanto ho speso ieri di gas", ["Ieri la caldaia"], {}),
    ("quanta corrente abbiamo consumato ieri", ["9,0 kWh", "3,60"], {"luce_": {g(1): 9.0}}),
    ("quanto ho consumato negli ultimi giorni", ["22,0 kWh", "2 giorni", "10,0 ore"], {}),
    ("quante ore è stata accesa la caldaia oggi", ["Oggi la caldaia", "2,0 ore", "3,00"], {}),
    ("quanto consumo", ["ultimo dato", "Oggi la caldaia"], {}),
    ("quanto consuma la casa adesso", ["manca un sensore"], {}),
    ("Quanto costa scaldare adesso?", ["0,80 €", "MOTIVO"], {}),
    ("conviene il clima o il gas?", ["0,80 €", "MOTIVO"], {}),
    ("Perché hai scelto i termosifoni?", ["MOTIVO"], {}),
    ("perche hai scelto cosi", ["MOTIVO"], {}),
    ("quanto ho risparmiato questo mese", ["Automatico"], {}),
    ("quanta batteria c'è", ["non è ancora"], {}),
    ("quanto produce il fotovoltaico", ["3000 W", "2600 W"], {"m": {"fv": 3000}}),
    ("che temperatura c'è in casa", ["19,6 °C", "8,0 °C"], {}),
    ("cosa c'è acceso", ["in funzione"], {}),
    ("che umidità c'è", ["Camera 55%"], {}),
    ("la batteria basta fino a domattina?", ["80%", "capacità"], {"m": {"soc": 80}}),
    ("quanta batteria c'è stanotte", ["80%", "pannelli si fermano"], {"m": {"soc": 80, "fv": 900}}),
    ("cosa sai fare", ["Puoi chiedermi"], {}),
    ("spegni i termosifoni", ["pagina in Home Assistant"], {}),
])
async def test_domande(domanda, attesi, k):
    r = await async_risposta(gino(**k), domanda)
    for a in attesi: assert a in r, r
    if "ieri di gas" in domanda or "caldaia oggi" in domanda: assert "elettricità" not in r
    if "corrente" in domanda: assert "caldaia" not in r

# Frasi sentite dal riconoscimento vocale
@pytest.mark.parametrize("d", ["Dammi lo Stato.", "Gino, dimmi lo stato della casa.", "Gino, com'è la situazione?", "come va Gino"])
async def test_stato(d):
    r = await async_risposta(gino(), d); assert "termosifoni" in r and "MOTIVO" not in r, r

@pytest.mark.parametrize("d,cerca", [
    ("Gino, dimmi come posso risparmiare.", ""), ("dammi un consiglio", ""), ("cosa posso fare per spendere meno", ""),
    ("lo stato della batteria", "batteria"), ("quanto gas è stato consumato ieri", "Ieri la caldaia"),
    ("quanto costa la corrente", "0,40 €/kWh"), ("cosa mi consigli, clima o termosifoni?", "MOTIVO"), ("ciao Gino", ""), ("grazie", ""),
])
async def test_altre(d, cerca):
    r = await async_risposta(gino(m={"soc": 71}), d); assert r and cerca in r, r

@pytest.mark.parametrize("simula", [True, False])
@pytest.mark.parametrize("d", ["come va", "come posso risparmiare", "perché", "quanto costa scaldare", "conviene la lavatrice", "quanta batteria c'è"])
async def test_non_si_ripete(d, simula):
    x = gino(m={"soc": 15, "consumo_base": 400}, simula=simula); prima = None; tutte = set()
    for _ in range(40):
        r = await async_risposta(x, d); assert r != prima, r
        assert ("simulat" in r) == simula, r
        assert "None" not in r and "  " not in r
        prima = r; tutte.add(r)
    assert len(tutte) >= 2

def test_non_capito():
    x = gino(); a, b = non_capito(x), non_capito(x)
    assert a != b and a.count("?") == 2 and len(a) < 170

async def test_sconosciuta():
    assert await async_risposta(gino(), "chi ha vinto il campionato") is None

async def test_mese():
    r = await async_risposta(gino(luce_={}), "quanto ho speso questo mese")
    assert "Non ho dati recenti" in r and "Questo mese la caldaia" in r
