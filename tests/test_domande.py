from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from types import SimpleNamespace as NS
import pytest
from homeassistant.util import dt as dt_util
from custom_components.gino_il_braccino.const import *
from custom_components.gino_il_braccino.domande import async_risposta, non_capito
from custom_components.gino_il_braccino import chiacchiere as ch
from custom_components.gino_il_braccino.motore import Misure, Parametri, conti

# Il fuso delle prove: al momento dell'import Home Assistant è ancora in UTC
OGGI = datetime.now(ZoneInfo("US/Pacific")).date()
def g(n): return OGGI - timedelta(days=n)

def gino(**k):
    m = Misure(**{**dict(prezzo_energia=.4, prezzo_gas_ora=1.5, fv=0, consumo_base=400, potenza_clima=2000, soc=None, esterna=8.0, minima_protetta=19.6), **k.pop("m", {})})
    e = conti(m, Parametri(caldaia_kw=7, limite_potenza=4500)); e.motivo = "MOTIVO."
    async def luce(da): return {x: v for x, v in k.get("luce_", {g(3): 10.0, g(2): 12.0}).items() if x >= da}
    async def caldaia(da): return {x: v for x, v in {g(2): 4.0, g(1): 6.0}.items() if x >= da}
    async def previsioni(e): return k.get("poi", list)()
    base = dict(misure=m, data=e, par=Parametri(caldaia_kw=7, limite_potenza=4500), simula=False, opt={C_FV: "x"}, elettro=[{S_NOME: "Asciugatrice", S_WATT: 1000}], attivi=[],
        modalita="consiglia", comanda=False, in_pausa=False, risparmio_oggi=0, risparmio_totale=0, dette={},
        ore_caldaia=lambda: 2.0, estate=False, stanze=[], umidita=lambda: [("Camera", 55.0)], async_luce=luce, async_caldaia=caldaia,
        meteo=lambda: k.get("cielo"), async_previsioni=previsioni, stagione_ora="inverno")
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

# ---------- chiacchiere ----------

def cielo(stato="sunny", **a): return NS(entity_id="weather.x", state=stato, attributes={"temperature": 9.0, "humidity": 80, "wind_speed": 12, **a})
def poi(giorni, **p):
    def calcola():  # il fuso delle prove c'è solo quando la prova parte
        q = datetime.combine(dt_util.now().date() + timedelta(days=giorni), datetime.min.time(), dt_util.get_default_time_zone())
        return [{"datetime": q.isoformat(), **p}]
    return calcola

def di(tema):
    if isinstance(tema, dict): return list(tema.values())
    return [f for s, ff in ch.SU_DI_LUI for f in ff if s.startswith(tema)]

@pytest.mark.parametrize("d", ["come stai", "Come stai Gino?", "come ti senti oggi", "stai bene?", "come sta", "come sta Gino"])
async def test_umore(d):
    x = gino(); tutte = {await async_risposta(x, d) for _ in range(60)}
    assert len(tutte) == 5 and not any("scaldare" in r or "elettricità" in r for r in tutte), tutte

@pytest.mark.parametrize("d", ["come va", "come sta la casa", "come stanno le cose in casa", "come stai andando", "come sta andando la casa", "tutto bene?"])
async def test_casa_non_umore(d):
    assert "termosifoni" in await async_risposta(gino(), d)

async def test_umore_situazioni():
    for k in ({"modalita": "spento"}, {"estate": True}, {"m": {"esterna": 25.0}}, {"m": {"fv": 6000}}, {"m": {"soc": 5}}):
        assert await async_risposta(gino(**k), "come stai")
    assert "batteria" in await async_risposta(gino(m={"soc": 5}), "come stai")

@pytest.mark.parametrize("d,cerca,k", [
    ("che tempo fa?", ["sole", "9,0 °C", "umidità 80%", "vento 12 km/h"], {"cielo": cielo()}),
    ("com'è il tempo adesso", ["nebbia"], {"cielo": cielo("fog")}),
    ("come è il tempo adesso", ["nebbia"], {"cielo": cielo("fog")}),
    ("che tempo fa", ["finestra"], {}),
    ("piove?", ["pioggia", "ombrello"], {"cielo": cielo("rainy")}),
    ("devo prendere l'ombrello?", ["non è prevista"], {"cielo": cielo(), "poi": poi(0, condition="sunny")}),
    ("devo prendere l'ombrello?", ["può piovere"], {"cielo": cielo(), "poi": poi(0, condition="cloudy", precipitation_probability=70)}),
    ("che tempo farà domani", ["Domani: sole", "da 3 a 11 gradi", "lavatrice"], {"cielo": cielo(), "poi": poi(1, condition="sunny", temperature=11, templow=3)}),
    ("domani piove?", ["Domani: pioggia", "80%", "Ombrello"], {"cielo": cielo(), "poi": poi(1, condition="rainy", precipitation_probability=80)}),
    ("che tempo fa dopodomani", ["Dopodomani?", "non le ho"], {"cielo": cielo()}),
    ("come mi vesto", ["giacca"], {"cielo": cielo()}),
    ("posso stendere i panni fuori?", ["rilavare"], {"cielo": cielo("rainy")}),
    ("che tempo fa", ["sole."], {"cielo": cielo(temperature=None, humidity=None, wind_speed=None)}),
    ("posso aprire le finestre?", ["8,0 °C", "cinque o dieci"], {}),
    ("quanto costa tenere accesa la stufetta", ["2000 W", "0,80 €"], {}),
    ("quanto consuma la tv", ["100 W", "0,04 €"], {}),
    ("quanto costa una lampadina accesa", ["meno di un centesimo"], {}),
    ("ho freddo", ["19,6 °C"], {}), ("ho caldo", ["l"], {}),
    ("quanto consuma il frigorifero", ["0,28 €"], {}), ("quanto costa caricare il telefono", ["meno di un centesimo"], {}),
    ("buona notte Gino", ["funzione: Asciugatrice"], {"attivi": ["Asciugatrice"]}),
    ("che ore sono", ["Sono le"], {}),
    ("che giorno è oggi", ["Oggi è"], {}),
])
async def test_tempo_e_aiuti(d, cerca, k):
    r = await async_risposta(gino(**k), d)
    for c in cerca: assert c in r, r
    assert "None" not in r and "  " not in r

@pytest.mark.parametrize("d,tra", [
    ("raccontami una barzelletta", ch.BATTUTE), ("mi racconti una battuta?", ch.BATTUTE), ("fammi ridere", ch.BATTUTE),
    ("dimmi una curiosità", ch.CURIOSITA), ("quanti anni hai", "quanti anni"), ("dove abiti", "dove"),
    ("sei proprio un tirchio", r"\b(tirchi"), ("ti voglio bene", r"\bti (amo"), ("sei simpatico", r"\bti (amo"),
    ("mi presti dei soldi", r"\b(prest"), ("sei un robot?", r"\bsei (un |"), ("meglio tu o Alexa", "(pensi"),
    ("chi ti ha creato", "chi ti ha"), ("hai fame?", "(hai"), ("qual è il tuo piatto preferito", "piatto"), ("ti piace il sole?", "ti piace"), ("posso farmi la doccia", r"\bdoccia"), ("buon anno Gino", r"\bauguri"),
])
async def test_chiacchiere(d, tra):
    frasi = di(tra); assert frasi
    x = gino(); viste = {await async_risposta(x, d) for _ in range(80)}
    assert viste == set(frasi), viste ^ set(frasi)

# Le domande serie non devono finire nelle chiacchiere
@pytest.mark.parametrize("d,cerca", [
    ("quanta batteria c'è stanotte", "80%"), ("quanto costa la luce", "€/kWh"), ("quanto produce il sole adesso", "fotovoltaico"),
    ("quanto ho consumato domenica", "€"), ("che temperatura c'è fuori", "8,0 °C"), ("ciao Gino", ""), ("quanto tempo è stata accesa la caldaia oggi", "2,0 ore"),
])
async def test_serie(d, cerca):
    r = await async_risposta(gino(m={"soc": 80}, cielo=cielo()), d); assert cerca in r and "Fuori adesso" not in r, r

async def test_trucchi():
    x = gino(); viste = [await async_risposta(x, "come possiamo risparmiare energia?") for _ in range(12)]
    for t in ch.TRUCCHI.values(): assert sum(t in r for r in viste) == 1
