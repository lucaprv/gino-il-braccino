"""Le domande a cui Gino risponde da solo, senza intelligenza artificiale."""

from __future__ import annotations

from datetime import date, timedelta
import random
import re
from typing import TYPE_CHECKING
import unicodedata

from homeassistant.util import dt as dt_util

from .const import C_CASA, C_FV, MOD_AUTOMATICO, MOD_SPENTO, S_NOME, S_WATT, WATT_ELETTRO
from .estate import ATTESA, DEUMIDIFICA, RAFFRESCA
from .motore import CLIMATIZZATORI, RIPOSO, TERMOSIFONI, batteria_per, notte, num

if TYPE_CHECKING:
    from .coordinator import Gino

MESI = (
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre"
).split()
APPARECCHI = {
    "asciug": "l'asciugatrice",
    "lavatric": "la lavatrice",
    "bucato": "la lavatrice",
    "panni": "la lavatrice",
    "lavastovigli": "la lavastoviglie",
    "forno": "il forno",
    "elettrodomestic": "un elettrodomestico",
}
GAS = r"\bgas\b|caldaia|termosifon|riscaldament"
LUCE = r"elettric|corrente|\bluce\b|kwh|chilowattor"
ESEMPI = (
    "Conviene fare la lavatrice adesso?",
    "Come posso risparmiare?",
    "Quanto ho consumato ieri?",
    "Quanto ho speso questo mese?",
    "Quanto costa scaldare adesso?",
    "Perché hai scelto così?",
    "Quanto ho risparmiato?",
    "Che temperatura c'è?",
    "Com'è l'umidità in casa?",
    "La batteria basta fino a domattina?",
)
# "stato" da solo può essere anche "quanto è stato consumato"
STATO = (
    r"\bcome (va|vanno|stai|sta|stanno|siamo|procede|butta)\b|\b(lo|uno|sullo|che) stato\b|"
    r"^stato\b|\bstato (della|di) (casa|cose)|situazion|resocont|riassun|riepilog|aggiorna|"
    r"\bnovita\b|tutto (bene|ok|a posto)|che (mi )?(dici|racconti)"
)
# Se la frase nomina una di queste cose, la domanda è su quella e non generica
PRECISO = rf"batteri|autonomia|\bnotte\b|stanotte|\bbuio\b|fotovoltaic|pannell|temperatur|umid|risparmi|\bieri\b|settiman|\bmese\b|{'|'.join(APPARECCHI)}"
CONSIGLIO = (
    r"consigl|sugger|\bcome\b.*(risparmiare|spendere|consumare)|"
    r"(spendere|consumare|pagare) (di )?meno|posso risparmiare|cosa (devo|dovrei|posso) fare|cosa faccio"
)


def _piana(testo: str) -> str:
    """Minuscole senza accenti: il riconoscimento vocale li mette a caso."""
    senza = unicodedata.normalize("NFD", testo.lower().replace("’", "'"))
    return "".join(c for c in senza if not unicodedata.combining(c))


def _scegli(gino: Gino, tema: str, frasi: tuple[str, ...] | list[str]) -> str:
    """Una frase a caso, ma mai la stessa due volte di fila sullo stesso tema."""
    nuove = [i for i in range(len(frasi)) if i != gino.dette.get(tema)] or [0]
    gino.dette[tema] = random.choice(nuove)
    return frasi[gino.dette[tema]]


def _a_giro(gino: Gino, tema: str, voci: dict[str, str], quante: int) -> list[str]:
    """Le voci dette meno di recente: così si alternano tutte."""
    storia = gino.dette.setdefault(tema, [])
    scelte = sorted(voci, key=lambda k: storia.index(k) if k in storia else -1)[:quante]
    storia[:] = [k for k in storia if k not in scelte] + scelte
    return [voci[k] for k in scelte]


def _giorno(g: date) -> str:
    return f"{'1º' if g.day == 1 else g.day} {MESI[g.month - 1]}"


def _maiuscola(testo: str) -> str:
    return testo[:1].upper() + testo[1:]


async def async_risposta(gino: Gino, domanda: str) -> str | None:
    """La risposta, o None se la domanda non è tra quelle conosciute."""
    q = _piana(domanda)

    def dice(schema: str) -> bool:
        return re.search(schema, q) is not None

    if dice(CONSIGLIO) and not dice(rf"\bclima\b|climatizz|condizionator|{GAS}|{'|'.join(APPARECCHI)}"):
        return _consiglio(gino)
    if dice(STATO) and not dice(PRECISO):
        return resoconto(gino)
    if dice(r"cosa (sai|puoi)|che domande|\baiuto\b|cosa posso chieder"):
        return f"Puoi chiedermi, per esempio: {' '.join(_esempi(gino, 4))}"
    if dice(r"\bchi sei\b|come ti chiami|presentati"):
        return (
            "Sono Gino il Braccino. Scelgo tra clima e termosifoni guardando sole, batteria e "
            "prezzi, e soffro per ogni euro che esce di casa."
        )
    if dice(r"\b(grazie|bravo)\b"):
        return _scegli(gino, "grazie", (
            "Di niente. I ringraziamenti sono gratis, li accetto volentieri.",
            "Figurati. Se vuoi ringraziarmi, spegni una luce.",
            "Prego. E questa risposta non ti è costata nulla.",
        ))
    if dice(r"\b(accendi|spegni|imposta|metti|alza|abbassa)\b"):
        return _scegli(gino, "comando", (
            "A voce rispondo soltanto. Per comandarmi usa la mia pagina in Home Assistant.",
            "Qui parlo e basta: i comandi sono nella mia pagina in Home Assistant.",
        ))
    if dice(r"risparmi"):
        return _risparmio(gino)
    if dice(r"\b(cosa|quali|che)\b.*(acces|funzion)"):
        return _accesi(gino)
    if trovato := next((k for k in APPARECCHI if k in q), None):
        return _elettrodomestico(gino, trovato)
    if dice(r"\bperche\b|\bmotivo\b|come mai"):
        return _perche(gino)

    passato = dice(r"\bieri\b|settiman|\bmese\b|ultimi|spes[oa]\b|spendend|consumat|costat|bollett")
    if not passato and dice(r"consum") and dice(r"\badesso\b|\bora\b|momento"):
        return _istantaneo(gino)
    if not passato and dice(r"cost|convien") and not dice(rf"{LUCE}|energia|prezz|tariff"):
        return _costo_caldo(gino)
    if not passato and dice(r"prezz|tariff|\b(costa|costano|pago|paghiamo)\b"):
        return _prezzi(gino)
    if dice(r"batteri|autonomia|\bnotte\b|stanotte|\bbuio\b"):
        testo = _batteria(gino)
        if gino.misure.soc is not None and not gino.misure.buio and dice(r"nott|domattina|domani"):
            testo += " Il conto per la notte lo faccio quando i pannelli si fermano."
        return testo
    if dice(r"\bsole\b|fotovoltaic|pannell|produ[ct]"):
        return _sole(gino)
    if passato or dice(rf"consum|{LUCE}") or (dice(GAS) and dice(r"quant|\bore\b|oggi")):
        return await _consumi(gino, q)
    if dice(r"umid|\bafa\b|rinfresc|raffresc|raffredd"):
        return _umidita(gino)
    if dice(r"temperatur|gradi|fredd|fresc|\bcaldo\b"):
        return _temperatura(gino)
    if dice(rf"\bclima\b|climatizz|condizionator|pompa di calore|scaldare|{GAS}"):
        return _perche(gino)
    if dice(r"modalita|\bacceso\b|\bspento\b|comandand|cosa (fai|stai facendo)"):
        return _stato(gino)
    if dice(r"^\W*(gino\W*)?(ciao|salve|buon\w+)\b"):
        return _scegli(gino, "ciao", (
            "Ciao! Dimmi pure, le domande non costano nulla.",
            "Eccomi, stavo contando i centesimi. Cosa vuoi sapere?",
            "Salve! Chiedi quello che vuoi, basta che non sia di alzare il termostato.",
        ))
    return None


def _esempi(gino: Gino, quanti: int) -> list[str]:
    return _a_giro(gino, "esempi", {e: e for e in ESEMPI}, quanti)


def non_capito(gino: Gino) -> str:
    """La domanda è sconosciuta: lo dice e suggerisce cosa chiedere."""
    scusa = _scegli(gino, "boh", (
        "Questa non la so, e inventare non è da me.",
        "Qui mi cogli impreparato.",
        "Non ho capito, o forse non è roba da braccini.",
        "A questa non so rispondere.",
    ))
    return f"{scusa} Prova con: {' '.join(_esempi(gino, 2))}"


# ---------- come va e consigli ----------


def _scelta(gino: Gino) -> str:
    """La decisione di adesso, in una frase."""
    d, comanda = gino.data.decisione, gino.comanda
    if gino.estate:
        return _scelta_estate(gino)
    if d == RIPOSO:
        return _scegli(gino, "scelta", (
            "Fuori si sta bene: non serve scaldare.",
            "Niente riscaldamento, fuori la temperatura basta e avanza. È il mio momento preferito.",
            "Oggi non si scalda: più economico di così non si può.",
        ))
    chi = "i clima" if d == CLIMATIZZATORI else "i termosifoni"
    if comanda:
        return _scegli(gino, "scelta", (
            f"Adesso per scaldare ho scelto {chi}.",
            f"In questo momento vado con {chi}.",
            f"La mia scelta di adesso: {chi}.",
        ))
    return _scegli(gino, "scelta", (
        f"Adesso per scaldare userei {chi}.",
        f"Fosse per me, in questo momento terrei accesi {chi}.",
        f"Il mio consiglio di adesso: {chi}.",
        f"Se decidessi io, ora andrei con {chi}.",
    ))


def _scelta_estate(gino: Gino) -> str:
    d, comanda = gino.data.decisione, gino.comanda
    if d in (RAFFRESCA, DEUMIDIFICA):
        cosa = "rinfresco" if d == RAFFRESCA else "tolgo un po' di umidità"
        farei = "rinfrescherei" if d == RAFFRESCA else "toglierei un po' di umidità"
        return _scegli(gino, "scelta", (
            f"Adesso {cosa}.",
            f"In questo momento {cosa}.",
        ) if comanda else (
            f"Fosse per me, adesso {farei}.",
            f"Se decidessi io, in questo momento {farei}.",
        ))
    if d == ATTESA:
        return _scegli(gino, "scelta", (
            "Un po' d'aria migliore servirebbe, ma aspetto il sole.",
            "Per rinfrescare aspetto che il sole basti: la rete costa.",
        ))
    return _scegli(gino, "scelta", (
        "In casa si sta bene: non serve rinfrescare.",
        "Niente clima adesso: l'aria va bene così, e costa zero.",
    ))


def _umidita(gino: Gino) -> str:
    """Umidità delle stanze e, d'estate, cosa ne penso."""
    if gino.estate:
        return f"{_finto(gino)}{gino.data.motivo}"
    voci = [f"{n} {num(u, 0)}%" for n, u in gino.umidita()]
    if not voci:
        return "Non ho un sensore di umidità da leggere."
    return f"Umidità in casa: {', '.join(voci)}. Per deumidificare con il sole serve la stagione estate."


def resoconto(gino: Gino) -> str:
    """Come va la casa: la scelta di adesso e due notizie, ogni volta diverse."""
    m, e, voci = gino.misure, gino.data, {}
    ore, gas = gino.ore_caldaia(), m.prezzo_gas_ora
    if ore is not None and gas and not (gino.estate and ore < 0.05):
        euro = f"{num(ore * gas)} €"
        voci["caldaia"] = (
            "Oggi la caldaia non è ancora partita, e il portafoglio ringrazia."
            if ore < 0.05
            else _scegli(gino, "caldaia", (
                f"Oggi la caldaia è stata accesa {num(ore, 1)} ore, circa {euro} di gas.",
                f"Di gas oggi siamo a circa {euro}, per {num(ore, 1)} ore di caldaia.",
                f"La caldaia oggi si è già mangiata circa {euro} in {num(ore, 1)} ore.",
            ))
        )
    if m.minima_protetta is not None or gino.estate:
        voci["temperatura"] = _temperatura(gino)
    if _ha_fv(gino):
        voci["sole"] = _sole(gino, False)
        if m.soc is not None:
            voci["batteria"] = _batteria(gino, False)
    if gino.attivi:
        voci["accesi"] = _accesi(gino)
    if e.costo_clima is not None and e.costo_gas is not None and e.decisione != RIPOSO:
        voci["costi"] = (
            f"Un'ora di caldo costa {num(e.costo_clima)} € con i clima e "
            f"{num(e.costo_gas)} € a gas."
        )
    if gino.risparmio_oggi >= 0.01:
        voci["risparmio"] = _risparmio(gino)
    spento = "Sono spento, quindi non comando nulla. " if gino.modalita == MOD_SPENTO else ""
    return f"{spento}{_finto(gino)}{_scelta(gino)} {' '.join(_a_giro(gino, 'notizie', voci, 2))}".strip()


def _consiglio(gino: Gino) -> str:
    """Consigli per spendere meno, presi dai numeri di adesso."""
    m, e, voci = gino.misure, gino.data, {}
    if gino.estate:
        voci["scelta"] = _scelta(gino)
        voci["gradi"] = (
            f"D'estate rinfresco fino a {num(gino.par_estate.temp_voluta, 1)} °C: un grado in più "
            "si sopporta e consuma meno."
        )
    elif m.minima_protetta is not None and m.minima_protetta - m.obiettivo >= 0.3:
        voci["gradi"] = (
            f"In casa ci sono {num(m.minima_protetta, 1)} °C e tu ne vuoi "
            f"{num(m.obiettivo, 1)}: puoi lasciare riposare il riscaldamento."
        )
    elif e.decisione != RIPOSO:
        voci["scelta"] = _scelta(gino)
        voci["gradi"] = (
            f"Hai chiesto {num(m.obiettivo, 1)} °C: mezzo grado in meno e un maglione in più "
            "fanno bene al portafoglio."
        )
    if m.prezzo_gas_ora and e.decisione == TERMOSIFONI:
        voci["caldaia"] = (
            f"Ogni ora di caldaia che eviti sono {num(m.prezzo_gas_ora)} € che restano in tasca."
        )
    if _ha_fv(gino):
        voci["sole"] = (
            f"Avanzano {num(e.surplus, 0)} W di sole: è il momento per gli elettrodomestici."
            if e.surplus >= 500
            else "Di sole ne avanza poco o niente: lavatrice e asciugatrice possono aspettare."
        )
    if gino.attivi and not (_ha_fv(gino) and e.surplus >= 500):
        voci["accesi"] = (
            f"{_accesi(gino)} Prima di avviare altro, aspetta che finisca."
        )
    if m.prezzo_energia:
        voci["energia"] = (
            f"Ogni kWh preso dalla rete costa {num(m.prezzo_energia)} €: "
            "quello che è acceso per niente, spegnilo."
        )
    if not voci:
        return "Adesso non ho niente da limare: stai già spendendo da braccino."
    return _finto(gino) + " ".join(_a_giro(gino, "consigli", voci, 2))


def _prezzi(gino: Gino) -> str:
    m, frasi = gino.misure, []
    if m.prezzo_energia is not None:
        frasi.append(f"L'elettricità costa {num(m.prezzo_energia)} €/kWh.")
    if m.prezzo_gas_ora is not None:
        frasi.append(f"Un'ora di caldaia accesa costa {num(m.prezzo_gas_ora)} €.")
    return " ".join(frasi) or "I prezzi non li ho: controllali nelle mie impostazioni."


# ---------- decisione e costi ----------


def _finto(gino: Gino) -> str:
    """Va detto sempre, ma non sempre uguale."""
    if not gino.simula:
        return ""
    return _scegli(gino, "finto", (
        "Attento, il fotovoltaico è simulato. ",
        "Premessa, il sole è ancora quello simulato. ",
        "Conti fatti con sole e batteria simulati. ",
    ))


def _ha_fv(gino: Gino) -> bool:
    return bool(gino.simula or gino.opt.get(C_FV))


def _perche(gino: Gino) -> str:
    return _finto(gino) + _scegli(gino, "perche", (
        f"{_scelta(gino)} {gino.data.motivo}",
        f"Il motivo è semplice. {gino.data.motivo}",
        f"Ho fatto due conti. {gino.data.motivo}",
    ))


def _costo_caldo(gino: Gino) -> str:
    e = gino.data
    if gino.estate:
        if e.decisione in (RAFFRESCA, DEUMIDIFICA) and e.costo_clima is not None:
            return (
                f"{_finto(gino)}È estate e non scaldo. Tenere acceso il clima adesso costa circa "
                f"{num(e.costo_clima)} € l'ora."
            )
        return "È estate: non scaldo nulla, quindi adesso il conto è zero."
    if e.costo_clima is None or e.costo_gas is None:
        return "Non posso fare il conto: mi manca il prezzo del gas o dell'energia."
    clima, gas = f"{num(e.costo_clima)} €", f"{num(e.costo_gas)} €"
    testo = _finto(gino) + _scegli(gino, "costo", (
        f"Adesso un'ora di clima costa {clima}, lo stesso calore a gas {gas}. ",
        f"Per un'ora di caldo spendi {clima} con i clima oppure {gas} a gas. ",
        f"Ho contato i centesimi: {clima} l'ora con i clima, {gas} per lo stesso calore a gas. ",
    ))
    if e.decisione == RIPOSO:
        return testo + "Ma fuori si sta bene: non serve scaldare."
    if e.decisione == CLIMATIZZATORI:
        return testo + "Io uso i clima."
    if e.costo_clima < e.costo_gas:
        # Il gas costa di più ma vince una regola: va detto quale
        return testo + f"Però scelgo i termosifoni. {e.motivo}"
    return testo + "Meglio i termosifoni."


def _risparmio(gino: Gino) -> str:
    if gino.risparmio_totale < 0.01:
        testo = "Per ora non ho risparmi da contare."
        if not gino.comanda:
            testo += " Li conto solo in Automatico, con il fotovoltaico vero."
        return testo
    oggi, tutto = f"{num(gino.risparmio_oggi)} €", f"{num(gino.risparmio_totale)} €"
    return _scegli(gino, "risparmio", (
        f"Oggi ti ho fatto risparmiare circa {oggi}, in tutto {tutto}.",
        f"Nel salvadanaio ci sono circa {tutto}, di cui {oggi} messi oggi.",
        f"Finora circa {tutto} salvati, {oggi} solo oggi. Non spenderli subito.",
    ))


# ---------- elettrodomestici ----------


def _accesi(gino: Gino) -> str:
    if not gino.elettro:
        return "Non so cosa è acceso: aggiungi gli elettrodomestici nelle mie impostazioni."
    if not gino.attivi:
        return _scegli(gino, "accesi", (
            "Tra gli elettrodomestici che conosco non ce n'è nessuno in funzione.",
            "Nessuno degli elettrodomestici che seguo è in funzione. Musica per le mie orecchie.",
        ))
    return f"In funzione adesso: {', '.join(gino.attivi)}."


def _elettrodomestico(gino: Gino, chiave: str) -> str:
    nome, m, e, p = APPARECCHI[chiave], gino.misure, gino.data, gino.par
    noto = next((x for x in gino.elettro if chiave in _piana(x[S_NOME])), None)
    if noto and noto[S_NOME] in gino.attivi:
        return f"{_maiuscola(nome)} è già in funzione."
    watt = noto[S_WATT] if noto else WATT_ELETTRO
    if m.prezzo_energia is None:
        return "Non posso fare il conto: mi manca il prezzo dell'energia."
    costo = f"{num(watt / 1000 * m.prezzo_energia)} € per ogni ora a {num(watt, 0)} W"
    if not _ha_fv(gino):
        return (
            "Il fotovoltaico non c'è ancora, quindi per me un'ora vale l'altra. "
            f"Dalla rete {nome} costa circa {costo}."
        )

    # I clima contano solo se sono davvero loro a scaldare
    clima = 0.0
    if gino.comanda and gino.estate:
        clima = e.da_fv + e.da_batteria + e.da_rete
    elif gino.comanda and e.decisione == CLIMATIZZATORI:
        clima = m.potenza_clima
    sole = max(m.fv - m.consumo_base - clima, 0)
    scoperto = max(m.consumo_base + clima - m.fv, 0)
    carica = m.soc is not None and m.soc > p.soc_min
    batteria = max(p.scarica_max - scoperto, 0) if carica else 0
    if m.buio and not batteria_per(m, p, watt, False):
        batteria = 0  # stanotte serve alla casa
    testo = _finto(gino)
    if sole >= watt:
        return testo + _scegli(gino, "si", (
            f"Sì, è il momento giusto: avanzano {num(sole, 0)} W di sole.",
            f"Vai, è il momento giusto: {num(sole, 0)} W di sole che avanzano, gratis.",
        ))
    if sole + batteria >= watt:
        return (
            f"{testo}Puoi farla: dal sole avanzano {num(sole, 0)} W e il resto lo mette la "
            f"batteria, che è al {num(m.soc, 0)}%."
        )
    rete = watt - sole - batteria
    if scoperto - (p.scarica_max if carica else 0) + rete > p.limite_potenza:
        return (
            f"{testo}Meglio aspettare: supereresti il limite di "
            f"{num(p.limite_potenza / 1000, 1)} kW."
        )
    watt_rete, euro = f"{num(rete, 0)} W", f"{num(rete / 1000 * m.prezzo_energia)} €"
    return testo + _scegli(gino, "aspetta", (
        f"Se puoi, aspetta il sole: adesso prenderesti {watt_rete} dalla rete, "
        f"circa {euro} ogni ora.",
        f"Mi piange il cuore: {watt_rete} dalla rete, circa {euro} ogni ora. "
        "Se non è urgente, aspetta il sole.",
    ))


# ---------- la casa adesso ----------


def _istantaneo(gino: Gino) -> str:
    if not gino.simula and not gino.opt.get(C_CASA):
        return (
            "Il consumo di questo momento non lo so: mi manca un sensore. "
            "Posso dirti quanto hai consumato nei giorni scorsi."
        )
    return (
        f"{_finto(gino)}Adesso la casa consuma circa {num(gino.misure.consumo_base, 0)} W, "
        "senza contare i clima."
    )


def _batteria(gino: Gino, avvisa: bool = True) -> str:
    if gino.misure.soc is None:
        return "La batteria non è ancora collegata."
    soc = f"{num(gino.misure.soc, 0)}%"
    return (_finto(gino) if avvisa else "") + _scegli(gino, "batteria", (
        f"La batteria è al {soc}.",
        f"In batteria c'è il {soc}.",
        f"Di riserva abbiamo il {soc} di batteria.",
    )) + _fino_al_sole(gino)


def _fino_al_sole(gino: Gino) -> str:
    """Al buio dice se la batteria arriva fino a domattina."""
    m, p = gino.misure, gino.par
    if not m.buio:
        return ""
    if m.soc <= p.soc_min:
        return " È buio e siamo al minimo: da qui in poi si paga la rete."
    if not (conto := notte(m, p)):
        return " Per dirti se basta fino al sole mi serve la sua capacità, nelle impostazioni."
    utili, servono = conto
    if utili >= servono:
        return (
            f" Alla casa basta fino al ritorno del sole: ci sono {num(utili, 1)} kWh utili e ne "
            f"servono circa {num(servono, 1)}."
        )
    return (
        f" Fino al ritorno del sole però non basta: ci sono {num(utili, 1)} kWh utili e ne "
        f"servono circa {num(servono, 1)}."
    )


def _sole(gino: Gino, avvisa: bool = True) -> str:
    if not _ha_fv(gino):
        return "Il fotovoltaico non è ancora collegato."
    m = gino.misure
    avanza = gino.data.surplus
    coda = (
        f"Avanzano {num(avanza, 0)} W."
        if avanza >= 1
        else _scegli(gino, "niente_sole", ("Non avanza nulla.", "Di regalato non resta niente."))
    )
    return (
        f"{_finto(gino) if avvisa else ''}Il fotovoltaico produce {num(m.fv, 0)} W e la casa ne "
        f"usa {num(m.consumo_base, 0)}, senza contare i clima. {coda}"
    )


def _temperatura(gino: Gino) -> str:
    m = gino.misure
    if gino.estate:
        voci = [
            f"{s.nome} {num(s.temperatura, 1)} °C" for s in gino.stanze if s.temperatura is not None
        ]
        fuori = "" if m.esterna is None else f" Fuori ci sono {num(m.esterna, 1)} °C."
        if not voci:
            return f"Non ho una temperatura di casa.{fuori}"
        return (
            f"In casa: {', '.join(voci)}. Rinfresco da {num(gino.par_estate.temp_max, 1)} °C "
            f"in su, se c'è sole.{fuori}"
        )
    dentro = (
        "Non ho una temperatura di casa"
        if m.minima_protetta is None
        else f"In casa ci sono {num(m.minima_protetta, 1)} °C"
    )
    fuori = "" if m.esterna is None else f" Fuori ci sono {num(m.esterna, 1)} °C."
    coda = ""
    if m.minima_protetta is not None:
        scarto = m.minima_protetta - m.obiettivo
        if scarto >= 0.3:
            coda = _scegli(gino, "sopra", (
                " Siamo già sopra.", " Più del dovuto, per i miei gusti.", " Basta e avanza."
            ))
        elif scarto <= -0.3:
            coda = _scegli(gino, "sotto", (
                " Manca ancora un po'.", " Nel frattempo un maglione non costa nulla."
            ))
    return f"{dentro}, tu ne vuoi {num(m.obiettivo, 1)}.{coda}{fuori}"


def _stato(gino: Gino) -> str:
    if gino.modalita == MOD_SPENTO:
        return "Sono spento: non comando nulla."
    if gino.modalita != MOD_AUTOMATICO:
        return "Sono in Consiglia: ti dico cosa farei, ma non tocco nulla."
    if gino.simula:
        return "Sono in Automatico, ma con il fotovoltaico simulato non comando nulla."
    if gino.in_pausa:
        return "Sono in pausa, perché qualcuno ha cambiato qualcosa a mano."
    return f"Sono in Automatico e comando io. {gino.data.motivo}"


# ---------- consumi dei giorni passati ----------


async def _consumi(gino: Gino, q: str) -> str:
    oggi = dt_util.now().date()
    ieri = oggi - timedelta(days=1)
    if re.search(r"\bmese\b", q):
        if re.search(r"scorso|passato", q):
            fine = oggi.replace(day=1) - timedelta(days=1)
            da, a, nome = fine.replace(day=1), fine, "Il mese scorso"
        else:
            da, a, nome = oggi.replace(day=1), oggi, "Questo mese"
    elif re.search(r"settiman|ultimi", q):
        da, a, nome = oggi - timedelta(days=7), ieri, "Negli ultimi 7 giorni"
    elif re.search(r"\bieri\b", q):
        da, a, nome = ieri, ieri, "Ieri"
    elif re.search(r"\boggi\b", q):
        da, a, nome = oggi, oggi, "Oggi"
    else:
        da, a, nome = None, None, ""

    solo_gas = re.search(GAS, q) and not re.search(LUCE, q)
    solo_luce = re.search(LUCE, q) and not re.search(GAS, q)
    frasi = []
    if not solo_gas:
        frasi.append(await _luce(gino, da, a, nome, oggi))
    if not solo_luce:
        frasi.append(await _gas(gino, da or oggi, a or oggi, nome or "Oggi", oggi))
    if any("€" in f for f in frasi):
        frasi.append("Gli euro sono calcolati con i prezzi di oggi.")
    return " ".join(frasi)


def _euro(quantita: float, prezzo: float | None) -> str:
    return f", circa {num(quantita * prezzo)} €" if prezzo else ""


def _copertura(giorni: list[date], da: date, a: date) -> str:
    """Dice se mancano dei giorni: i dati arrivano in ritardo."""
    if len(giorni) == (a - da).days + 1:
        return ""
    quanti = "un giorno" if len(giorni) == 1 else f"{len(giorni)} giorni"
    return f" Ho i dati di {quanti}, l'ultimo è il {_giorno(giorni[-1])}."


async def _luce(gino: Gino, da: date | None, a: date | None, nome: str, oggi: date) -> str:
    inizio = min(da or oggi, oggi - timedelta(days=8))
    dati = {g: v for g, v in (await gino.async_luce(inizio)).items() if g < oggi}
    prezzo = gino.misure.prezzo_energia
    if not dati:
        return "Non ho dati recenti sull'elettricità."
    ultimo = max(dati)
    if da is None:
        return (
            f"L'ultimo dato dell'elettricità è del {_giorno(ultimo)}: "
            f"{num(dati[ultimo], 1)} kWh{_euro(dati[ultimo], prezzo)}."
        )
    giorni = sorted(g for g in dati if da <= g <= a)
    if not giorni:
        return (
            f"{nome}: il dato dell'elettricità non è ancora arrivato. L'ultimo è del "
            f"{_giorno(ultimo)}: {num(dati[ultimo], 1)} kWh{_euro(dati[ultimo], prezzo)}."
        )
    totale = sum(dati[g] for g in giorni)
    return (
        f"{nome} hai prelevato {num(totale, 1)} kWh di elettricità{_euro(totale, prezzo)}."
        f"{_copertura(giorni, da, a)}"
    )


async def _gas(gino: Gino, da: date, a: date, nome: str, oggi: date) -> str:
    dati = await gino.async_caldaia(da) if da < oggi else {}
    if (adesso := gino.ore_caldaia()) is not None:
        dati[oggi] = adesso
    giorni = sorted(g for g in dati if da <= g <= a)
    if not giorni:
        return f"{nome}: non so quanto è stata accesa la caldaia."
    totale = sum(dati[g] for g in giorni)
    return (
        f"{nome} la caldaia è stata accesa {num(totale, 1)} ore"
        f"{_euro(totale, gino.misure.prezzo_gas_ora)} di gas.{_copertura(giorni, da, a)}"
    )
