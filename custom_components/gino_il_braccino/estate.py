"""Il cervello estivo di Gino: raffresca e deumidifica con sole e batteria, mai dalla rete.

Come motore.py non dipende da Home Assistant. Ogni climatizzatore è una stanza a sé.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .motore import (
    Esito,
    Memoria,
    Misure,
    Parametri,
    batteria_per,
    conti_energia,
    nota_batteria,
    num,
    segna,
)

RAFFRESCA = "raffresca"
DEUMIDIFICA = "deumidifica"
ATTESA = "attesa"
BENE = "riposo"

INVERNO = "inverno"
ESTATE = "estate"

FREDDO, SECCO, SPENTO = "cool", "dry", "off"
MODI_ESTIVI = (FREDDO, SECCO)

GIORNO = 86400
MARGINE_STAGIONE = 4  # gradi tra l'inizio e la fine dell'estate
MARGINE_UMIDITA = 5
MARGINE_SOLE = 0.8  # chi è già acceso resiste a un po' meno produzione
FRESCO_DRY = 2  # deumidificare raffredda: sotto questo margine sarebbe troppo


@dataclass(frozen=True)
class ParametriEstate:
    """Soglie scelte dall'utente."""

    temp_max: float = 26
    temp_voluta: float = 25
    umidita_max: float = 65
    sole_minimo: float = 1500
    notte: bool = True  # al buio si può usare la batteria


@dataclass(frozen=True)
class Stanza:
    """Un climatizzatore e l'aria che ha intorno."""

    entita: str
    nome: str
    watt: float
    temperatura: float | None = None
    umidita: float | None = None
    modi: tuple[str, ...] = MODI_ESTIVI
    a_mano: bool = False
    persa: bool = False  # non risponde da pochi secondi: resta com'era


def media_esterna(prima: float | None, valore: float, passati: float) -> float:
    """Media mobile di circa un giorno, così una notte fresca non cambia stagione."""
    if prima is None:
        return valore
    return prima + (valore - prima) * (1 - math.exp(-max(passati, 0) / GIORNO))


def stagione(ora: str, media: float | None, soglia: float, mese: int) -> str:
    """Estate o inverno, con un margine largo per non rimbalzare."""
    if media is None:
        return ESTATE if 6 <= mese <= 9 else INVERNO
    if ora == ESTATE:
        return ESTATE if media > soglia - MARGINE_STAGIONE else INVERNO
    return ESTATE if media >= soglia else INVERNO


def bisogno(s: Stanza, ora: str, pe: ParametriEstate) -> str:
    """Cosa servirebbe in questa stanza, senza guardare il sole."""
    t, u = s.temperatura, s.umidita
    if (
        t is not None
        and FREDDO in s.modi
        and (t > pe.temp_voluta if ora == FREDDO else t >= pe.temp_max)
    ):
        return FREDDO
    if (
        u is not None
        and SECCO in s.modi
        and (u > pe.umidita_max - MARGINE_UMIDITA if ora == SECCO else u >= pe.umidita_max)
        and (t is None or t >= pe.temp_voluta - FRESCO_DRY - (1 if ora == SECCO else 0))
    ):
        return SECCO
    return SPENTO


def _aria(s: Stanza) -> str:
    voci = []
    if s.temperatura is not None:
        voci.append(f"{num(s.temperatura, 1)} °C")
    if s.umidita is not None:
        voci.append(f"umidità {num(s.umidita, 0)}%")
    return f"{s.nome} ({', '.join(voci)})" if voci else s.nome


def _elenco(voci: list[str]) -> str:
    return " e ".join(filter(None, [", ".join(voci[:-1]), voci[-1]])) if voci else ""


def _kw(watt: float) -> str:
    return f"{num(watt, 0)} W" if watt < 1000 else f"{num(watt / 1000, 1)} kW"


def decidi_estate(
    stanze: list[Stanza],
    m: Misure,
    p: Parametri,
    pe: ParametriEstate,
    mem: Memoria,
    adesso: float,
) -> tuple[Esito, dict[str, str]]:
    """Sceglie stanza per stanza. Restituisce l'esito e il modo voluto di ogni clima libero."""
    avanza = m.fv - max(m.consumo_base, 0)
    batteria = p.scarica_max if m.soc is not None and m.soc > p.soc_min else 0.0
    voluti: dict[str, str] = {}
    trattenute, in_attesa = [], []
    usati = per_clima = 0.0
    for s in stanze:
        if s.a_mano:
            mem.stanze.pop(s.entita, None)
    libere = [s for s in stanze if not s.a_mano]

    def ora_di(s: Stanza) -> tuple[str, float]:
        modo, dal = mem.stanze.get(s.entita, (SPENTO, 0))
        return modo, dal

    # Prima chi è già acceso, poi chi sta peggio
    def ordine(s: Stanza) -> tuple[bool, bool, float]:
        modo = bisogno(s, ora_di(s)[0], pe)
        caldo = (s.temperatura or 0) - pe.temp_max
        umido = (s.umidita or 0) - pe.umidita_max
        return ora_di(s)[0] == SPENTO, modo != FREDDO, -(caldo if modo == FREDDO else umido)

    for s in sorted(libere, key=ordine):
        ora, dal = ora_di(s)
        acceso = ora != SPENTO
        serve = ora if s.persa else bisogno(s, ora, pe)
        aiuto = batteria_per(m, p, usati + s.watt, acceso)
        if m.buio:
            momento_ok = pe.notte and aiuto > 0
        else:
            momento_ok = m.fv >= pe.sole_minimo * (MARGINE_SOLE if acceso else 1)
        # Chi è già acceso tollera un piccolo prelievo, chi è spento no
        energia_ok = momento_ok and usati + s.watt <= avanza + aiuto + (
            p.tolleranza_rete if acceso else 0
        )
        entro_limite = max(usati + s.watt - avanza, 0) - batteria <= p.limite_potenza
        modo = serve if serve != SPENTO and energia_ok and entro_limite else SPENTO
        if (
            modo != ora
            and dal
            and adesso - dal < p.tempo_minimo_s
            and (not acceso or entro_limite)
        ):
            if acceso:
                trattenute.append(s)
            modo = ora
        if modo != ora:
            mem.stanze[s.entita] = [modo, adesso]
        voluti[s.entita] = modo
        if modo != SPENTO:
            usati += s.watt
            per_clima = max(per_clima, aiuto)
        elif serve != SPENTO:
            in_attesa.append(s)

    e = conti_energia(m, p, usati, per_clima)
    fredde = [_aria(s) for s in libere if voluti[s.entita] == FREDDO]
    secche = [_aria(s) for s in libere if voluti[s.entita] == SECCO]
    if fredde or secche:
        e.decisione = RAFFRESCA if fredde else DEUMIDIFICA
        fatti = _elenco(
            ([f"raffresco {_elenco(fredde)}"] if fredde else [])
            + ([f"deumidifico {_elenco(secche)}"] if secche else [])
        )
        fatti = f"{fatti[0].upper()}{fatti[1:]}"
        if m.buio:
            e.motivo = f"{fatti}.{nota_batteria(m, p, per_clima > 0)}"
        else:
            e.motivo = f"{fatti}: il sole produce {_kw(m.fv)}"
            e.motivo += (
                f" e ne avanzano {_kw(avanza)}." if avanza >= 1 else ", ma adesso non avanza nulla."
            )
            if e.da_batteria >= 1:
                e.motivo += f" {_kw(e.da_batteria)} li mette la batteria."
        if trattenute:
            e.motivo += (
                f" Tengo acceso ancora un po' {_elenco([s.nome for s in trattenute])}, "
                "per non accendere e spegnere di continuo."
            )
        if in_attesa:
            e.motivo += f" Per {_elenco([s.nome for s in in_attesa])} devo ancora aspettare."
    elif in_attesa:
        e.decisione = ATTESA
        e.motivo = f"Servirebbe aria migliore in {_elenco([_aria(s) for s in in_attesa])}, "
        fermi = all(
            (x := mem.stanze.get(s.entita))
            and x[1]
            and adesso - x[1] < p.tempo_minimo_s
            for s in in_attesa
        )
        minimo = min(s.watt for s in in_attesa)
        if fermi:
            e.motivo += "ma ho spento da poco: aspetto prima di riaccendere."
        elif m.buio:
            if m.soc is None:
                e.motivo += "ma è buio e una batteria non c'è: aspetto il sole."
            elif not pe.notte:
                e.motivo += "ma è buio e di notte non uso la batteria per rinfrescare."
            else:
                e.motivo += f"ma aspetto il sole.{nota_batteria(m, p)}"
        elif m.fv < pe.sole_minimo:
            e.motivo += (
                f"ma il sole produce {_kw(m.fv)} e ne voglio almeno {_kw(pe.sole_minimo)}."
            )
        else:
            e.motivo += (
                f"ma dal sole avanzano {_kw(max(avanza, 0))} e ne servono almeno {_kw(minimo)}."
            )
            e.motivo += nota_batteria(m, p)
    else:
        e.decisione = BENE
        note = [s for s in libere if s.temperatura is not None or s.umidita is not None]
        if note:
            e.motivo = f"Non serve rinfrescare: {_elenco([_aria(s) for s in note])}."
        elif libere:
            e.motivo = "Non conosco temperatura e umidità delle stanze: non accendo nulla."
        elif not stanze:
            e.motivo = "Nessun climatizzatore è raggiungibile."
        else:
            e.motivo = "I climatizzatori li stai già usando tu."
    if mano := [s.nome for s in stanze if s.a_mano]:
        e.motivo += f" Non tocco {_elenco(mano)}: lo hai comandato a mano." if len(mano) == 1 else (
            f" Non tocco {_elenco(mano)}: li hai comandati a mano."
        )
    return segna(e, mem, adesso), voluti
