"""Le chiacchiere di Gino: come sta lui, che tempo fa, trucchi e battute."""

from __future__ import annotations

from datetime import date, timedelta
import re
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from .const import C_FV, MOD_SPENTO
from .frasi import a_giro, scegli
from .motore import CLIMATIZZATORI, RIPOSO, num

if TYPE_CHECKING:
    from .coordinator import Gino

# "Come stai" è per lui, "come va" e "come sta la casa" sono per la casa
UMORE = (
    r"\bcome (stai|ti senti|te la passi)\b(?! (andando|messo))|\bcome sta( gino\b.*)?\W*$|"
    r"\b(stai|ti senti) (bene|male)\b|di che umore|sei (triste|felice|contento|arrabbiato|preoccupato)"
)
METEO = (
    r"\bche tempo\b(?! (minim|massim))|\b(il|sul|del) tempo\b.*\b(adesso|ora|oggi|domani|dopodomani|fuori)\b|"
    r"\b(com'?\s?e|come sara|come e) (il )?tempo\b|\bmeteo\b|\bprevision|\bpiov|\bpiogg|\bombrell|"
    r"\bnevic|\bneve\b|\bnuvol|\btemporal[ei]\b|\bvento\b|\bmi (vesto|copro)\b|cosa (mi )?metto|"
    r"\bdomani\b.*\bsole\b|\bsole\b.*\bdomani\b|\bstend(ere|o)\b"
)
TEMPO = {
    "clear-night": "sereno",
    "cloudy": "coperto",
    "exceptional": "tempo fuori dal comune",
    "fog": "nebbia",
    "hail": "grandine",
    "lightning": "temporale",
    "lightning-rainy": "temporale con pioggia",
    "partlycloudy": "parzialmente nuvoloso",
    "pouring": "pioggia forte",
    "rainy": "pioggia",
    "snowy": "neve",
    "snowy-rainy": "neve mista a pioggia",
    "sunny": "sole",
    "windy": "vento",
    "windy-variant": "vento e nuvole",
}
BAGNATO = {"hail", "lightning", "lightning-rainy", "pouring", "rainy", "snowy", "snowy-rainy"}
GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
NOMI_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")

TRUCCHI = {
    "lavatrice": "Lavatrice a pieno carico e a 30 gradi: quasi tutta l'energia serve a scaldare l'acqua.",
    "lavastoviglie": "In lavastoviglie scegli il programma eco: dura di più ma consuma meno.",
    "standby": "Una ciabatta con l'interruttore spegne in un colpo tutto quello che resta in standby.",
    "forno": "Spegni il forno qualche minuto prima: finisce di cuocere con il calore che ha già.",
    "coperchio": "Metti il coperchio alla pentola: l'acqua bolle prima e il conto resta basso.",
    "led": "Se hai ancora lampadine vecchie, cambiale: i LED fanno la stessa luce con molto meno.",
    "termosifoni": "Non coprire i termosifoni con tende, mobili o panni: scaldano loro e non te.",
    "tapparelle": "D'inverno abbassa le tapparelle appena fa buio, d'estate quando ci batte il sole.",
    "filtri": "Pulisci i filtri dei climatizzatori: con i filtri sporchi consumano di più.",
    "frigo": "Non mettere cibi caldi in frigo e lascia un po' d'aria dietro: lavorerà meno.",
    "asciugatrice": "Quando si può, stendi i panni: l'aria asciuga gratis, l'asciugatrice no.",
    "porte": "Tieni chiuse le porte delle stanze che non usi: si scalda solo quello che serve.",
}
BATTUTE = {
    "luce": "Perché tengo sempre la luce spenta? Perché le idee brillanti le ho lo stesso, e gratis.",
    "maglione": "Il mio termostato preferito è di lana, ha le maniche e si lava a 30 gradi.",
    "natale": "Il mio albero di Natale ha una lucina sola. La accendo il 25, dalle otto alle otto e cinque.",
    "braccino": "Ho il braccino così corto che per arrivare al portafoglio mi serve la scala. E la scala non la compro.",
    "sole": "Il sole è il mio migliore amico: lavora tutto il giorno e non ha mai mandato una bolletta.",
    "dieta": "La caldaia si è messa a dieta. L'ho convinta io, facendole vedere il prezzo del gas.",
    "frigo": "Apro il frigo solo se so già cosa prendere. Per pensare c'è il corridoio, che è buio.",
    "bolletta": "Ho letto un libro dell'orrore. Dodici capitoli, uno ogni mese, spediti dal gestore.",
    "regalo": "Per il compleanno ho regalato un caricatore solare. Funziona benissimo, da maggio in poi.",
    "corrente": "Vado contro corrente: più ne passa dal contatore, più mi arrabbio.",
}
CURIOSITA = {
    "tonnellata": "Con un solo kWh si potrebbe sollevare una tonnellata di circa 360 metri. Trattalo con rispetto.",
    "clima": "Un climatizzatore non crea il calore, lo sposta da fuori a dentro: per questo ne rende più di quanta corrente usa.",
    "stufetta": "Una stufetta elettrica dà un kWh di calore per ogni kWh speso. Un climatizzatore di solito ne dà circa tre.",
    "grado": "Un grado in meno in casa può tagliare i consumi del riscaldamento di circa il 5-10%.",
    "umidita": "Con l'aria molto umida lo stesso caldo si sopporta peggio: a volte basta deumidificare.",
}
POESIE = (
    "Sole che splendi sopra il tetto mio, tu fai la luce e il conto lo faccio io.",
    "Caldaia bella, caldaia cara, ogni tua fiamma è una spesa amara.",
    "Trenta giorni ha novembre, il gas costa sempre, e io con un maglione passo anche dicembre.",
)
# Cosa si chiede, il nome da dire e i watt tipici mentre è acceso
TIPICI = (
    (r"stufett|termoventilator|stufa elettric", "una stufetta elettrica", 2000),
    (r"\bphon\b|\bfon\b|asciugacapelli", "un asciugacapelli", 1800),
    (r"ferro da stiro|\bstirare\b", "un ferro da stiro", 2000),
    (r"\btv\b|televis", "un televisore", 100),
    (r"lampadin|\bled\b", "una lampadina LED", 10),
    (r"\bcomputer\b|\bpc\b", "un computer fisso", 150),
    (r"microonde", "un microonde", 1200),
    (r"aspirapolver", "un aspirapolvere", 800),
    (r"ventilator", "un ventilatore", 50),
    (r"bollitor", "un bollitore", 2000),
    (r"induzion", "una piastra a induzione", 1800),
)


# ---------- lui ----------


def umore(gino: Gino) -> str:
    """Come sta Gino: scherza, ma secondo quello che succede davvero in casa."""
    m, e = gino.misure, gino.data
    if gino.modalita == MOD_SPENTO:
        frasi = (
            "Sono spento, quindi riposatissimo. Consumo zero: la mia versione migliore.",
            "Mi hai messo a dormire. Sogno bollette piccole piccole.",
        )
    elif e.decisione == CLIMATIZZATORI and not e.da_rete:
        frasi = (
            "Benissimo! Si scalda senza chiedere niente alla rete: mi viene quasi da offrire un caffè. Quasi.",
            "Una meraviglia: il caldo c'è e il contatore dorme. Sono commosso.",
            "Mai stato meglio. Oggi potrei perfino comprare le calze nuove, ma non esageriamo.",
        )
    elif gino.estate:
        frasi = (
            "Sudo solo quando gira il contatore. Per il resto, tutto bene.",
            "Bene, sto all'ombra. È gratis e non fa rumore.",
            "Accaldato ma felice: d'estate la caldaia non mi dà pensieri.",
        )
    elif e.decisione == RIPOSO:
        frasi = (
            "In vacanza! Fuori si sta bene, non si scalda niente e il portafoglio sorride.",
            "Da re: riscaldamento fermo e spesa zero. Le ferie come piacciono a me.",
        )
    else:
        ora = f"{num(m.prezzo_gas_ora)} €" if m.prezzo_gas_ora else "qualche moneta"
        frasi = (
            f"Tiro avanti. Ogni ora di caldaia sono {ora} che mi salutano dalla finestra.",
            "Bene, grazie, ma ho un occhio sulla caldaia e uno sul portafoglio: mi viene il mal di testa.",
            "Come uno che sente partire la caldaia: sorrido, ma dentro conto i centesimi.",
            "Si stringe la cinghia. Che tanto è di seconda mano.",
            "Meglio di te quando apri la bolletta.",
        )
    testo = scegli(gino, "umore", frasi)
    if m.soc is not None and not gino.simula and m.soc <= gino.par.soc_min:
        testo += " E poi la batteria è quasi a terra, un po' come me il lunedì."
    return testo


# Le domande su di lui e le chiacchiere: parole da cercare e risposte possibili
SU_DI_LUI = (
    (r"quanti anni hai|quando sei nato", (
        "Pochi, ma ben risparmiati.",
        "L'età non la dico: a ogni compleanno mi toccherebbe comprare le candeline.",
    )),
    (r"dove (abiti|vivi|sei)\b|dove ti trovi", (
        "Vivo dentro Home Assistant. Affitto zero, bollette a carico tuo: l'affare della vita.",
        "Abito qui in casa, vicino al contatore. Lo tengo d'occhio.",
    )),
    (r"chi ti ha (creato|fatto|inventato|programmato)", (
        "Uno che aveva appena letto la bolletta.",
        "Sono nato da un'idea semplice: spendere meno. Il resto l'ha fatto la disperazione per il prezzo del gas.",
    )),
    (r"\b(tirchi|taccagn|spilorci|avar[oi]\b)", (
        "Tirchio io? Diciamo diversamente generoso.",
        "Non sono tirchio, sono in anticipo sulla prossima bolletta.",
        "Grazie del complimento! È pure gratis.",
    )),
    (r"\bti (amo|adoro)\b|(ti|mi) (voglio|vuoi) bene|sei (simpatic|carin|bell|fort|grand|mitic)", (
        "Mi fai arrossire. Per fortuna arrossire non consuma.",
        "Anch'io ti voglio bene, soprattutto quando spegni la luce uscendo.",
        "Il modo più bello per dirmelo è chiudere la finestra con i termosifoni accesi.",
    )),
    (r"\bsei (uno |un |proprio |davvero )*(scem|stupid|inutil|brutt|antipatic|noios|idiot)", (
        "Le offese sono gratis, quindi le accetto. Le bollette invece le contesto.",
        "Sarà, ma intanto i conti di casa li faccio io.",
    )),
    (r"\b(fidanzat|sposat|moglie|innamorat)", (
        "Sono fedele al sole. Lei non lo sa, ma è l'unica fonte che non mi chiede soldi.",
        "Single: una cena per due costa il doppio.",
    )),
    (r"(hai|avuto) (fame|sete|mangiato)|cosa mangi|\bti offro\b", (
        "Io mangio solo watt, e possibilmente quelli del sole.",
        "Se offri tu, ho sempre fame.",
    )),
    (r"\b(sei stanco|sei sveglio|stai dormendo|\bdormi\b)", (
        "Sempre sveglio: rifaccio i conti ogni minuto. Le bollette non dormono mai.",
        "Riposo un occhio alla volta, l'altro guarda il contatore.",
    )),
    (r"\bsei (un |una |davvero |vero |uno )*(robot|uman|person|intelligenza|computer|vero\b)", (
        "Sono un programma con il cuore d'oro. Tranquillo, è placcato: quello vero costava troppo.",
        "Sono fatto di conti e di pazienza. Le risposte che conosco le trovo da solo, senza intelligenza artificiale.",
    )),
    (r"(pensi|meglio|conosci|amic\w*|preferisci|simpatic\w*)\b.*\b(alexa|siri|chatgpt|gemini|claude)\b", (
        "Brava gente, sanno un sacco di cose. Ma chi spegne la luce quando esce? Io, col pensiero.",
        "Andiamo d'accordo: loro sanno tutto, io so quanto costa.",
    )),
    (r"\b(prest\w+|dai|dammi|regal\w+)\b.*\b(soldi|euro|denaro)\b", (
        "Volentieri! Ma ho il braccino corto e il portafoglio lontano.",
        "Soldi no, consigli quanti ne vuoi: quelli te li regalo.",
    )),
    (r"\bsegreto\b|\bsogn[oi]\b", (
        "Il mio sogno? Una bolletta con scritto: per questo mese, lasci stare.",
        "Sogno pannelli che producono anche di notte. Mi sveglio sempre sul più bello.",
    )),
    (r"piatto preferito|cosa (si )?(mangi|cucin)\w* (stasera|oggi|a (cena|pranzo))", (
        "Insalata: si prepara a freddo e il forno resta spento.",
        "Pasta, con il coperchio sulla pentola. È la mia ricetta segreta.",
        "Quello che c'è in frigo, purché tu lo scelga prima di aprirlo.",
    )),
    (r"ti piace (il sole|l'estate|l'inverno|il mare)", (
        "Il sole è il mio colore preferito.",
        "Mi piace tutto quello che è gratis: sole, vento e assaggi al supermercato.",
    )),
    (r"\bdoccia\b|\bbagno caldo\b", (
        "Certo, ma una canzone sola, e scegline una corta.",
        "Fai pure. Oltre i cinque minuti però comincio a tossire dal contatore.",
    )),
    (r"\bmi annoio\b|\bche noia\b", (
        "Giochiamo a chi spegne più luci. Ti avverto: sono imbattuto.",
        "Fai il giro della casa e cerca cosa è rimasto in standby. È gratis e fa risparmiare.",
    )),
    (r"\bauguri\b|buon (natale|anno|compleanno|capodanno)|buone feste|buona pasqua", (
        "Auguri anche a te! Che sia un anno pieno di sole e povero di bollette.",
        "Tanti auguri! Il mio regalo è un consiglio: spegni una luce e brinda.",
    )),
)


def chiacchiera(gino: Gino, q: str) -> str | None:
    """Risposte leggere e piccoli aiuti; None se la domanda è un'altra."""

    def dice(schema: str) -> bool:
        return re.search(schema, q) is not None

    if dice(r"barzellett|\bbattuta\b|fammi ridere|qualcosa di (divertente|simpatico)|\bscherz"):
        return a_giro(gino, "battute", BATTUTE, 1)[0]
    if dice(r"curiosita|\bdimmi qualcosa\W*$|lo sapevi|qualcosa di interessante"):
        return a_giro(gino, "curiosita", CURIOSITA, 1)[0]
    if dice(r"\bcant(a|ami|are)\b|canzon|poesi|filastrocc|\brima\b"):
        return scegli(gino, "poesie", POESIE)
    if dice(r"che or[ae] (sono|e)\b|dimmi l'ora"):
        return f"Sono le {dt_util.now():%H:%M}. L'ora giusta per spegnere qualcosa."
    if dice(r"che giorno e\b"):
        oggi = dt_util.now()
        return f"Oggi è {NOMI_GIORNI[oggi.weekday()]} {oggi.day}/{oggi.month}/{oggi.year}."
    if dice(r"buona ?notte"):
        return _buonanotte(gino)
    if dice(r"\b(finestr|arieggi|cambiare aria)"):
        return _finestre(gino)
    if dice(r"chi\b.*\bluc[ei] acces|(luce|luci|tv|televisione) (e |sono )?rimast[ae] acces"):
        return scegli(gino, "colpevole", (
            "Il colpevole torna sempre sul luogo del delitto. Aspettalo vicino all'interruttore.",
            "Io no di sicuro. Interroga chi ha meno di vent'anni.",
        ))
    if dice(r"cost|consum|spend|convien|quanto"):
        if dice(r"frigo|congelator|freezer"):
            return _al_colpo(gino, "Un frigorifero recente usa di solito meno di un kWh al giorno", 0.7, "al giorno")
        if dice(r"(caric|ricaric).*(telefon|cellular|smartphone)"):
            return _al_colpo(gino, "Una ricarica del telefono usa circa 0,02 kWh", 0.02, "a ricarica")
        for schema, nome, watt in TIPICI:
            if dice(schema):
                return _tipico(gino, nome, watt)
    if dice(r"\bho (tanto |molto |un po' di |troppo )?freddo\b") and not gino.estate:
        return _freddo(gino)
    if dice(r"\bho (tanto |molto |un po' di |troppo )?caldo\b") and not gino.estate:
        return scegli(gino, "caldo", (
            "Musica per le mie orecchie! Abbassa di mezzo grado e festeggiamo.",
            "Togli il maglione prima di aprire la finestra: quel caldo l'abbiamo pagato.",
        ))
    for i, (schema, frasi) in enumerate(SU_DI_LUI):
        if dice(schema):
            return scegli(gino, f"lui{i}", frasi)
    return None


def _buonanotte(gino: Gino) -> str:
    testo = scegli(gino, "notte", (
        "Buonanotte! Ultimo giro: luci spente, finestre chiuse, sogni gratis.",
        "Buonanotte. Il contatore lo guardo io.",
        "Dormi bene. Sotto le coperte si sta caldi e non si paga niente.",
    ))
    if gino.attivi:
        testo += f" È ancora in funzione: {', '.join(gino.attivi)}."
    return testo


def _finestre(gino: Gino) -> str:
    fuori, dentro = gino.misure.esterna, gino.misure.minima_protetta
    if fuori is None:
        return "Non so quanti gradi ci sono fuori. Nel dubbio: apri tutto per cinque minuti e poi richiudi."
    gradi = f"Fuori ci sono {num(fuori, 1)} °C"
    if gino.estate:
        stanze = [s.temperatura for s in gino.stanze if s.temperatura is not None]
        if not stanze:
            return f"{gradi}. Apri quando fuori è più fresco che dentro, di solito la sera e la mattina presto."
        if fuori < min(stanze):
            return f"{gradi}, più fresco che in casa: apri pure, è il condizionatore che piace a me."
        return f"{gradi}, più caldo che in casa: tieni chiuso e apri quando rinfresca."
    if dentro is not None and fuori >= dentro:
        return f"{gradi}, più caldo che in casa: spalanca, è calore gratis."
    if fuori >= 18:
        return f"{gradi}: apri tranquillo."
    return (
        f"{gradi}. Apri tutto per cinque o dieci minuti e poi richiudi: l'aria cambia e i muri "
        "restano caldi. La finestra socchiusa per ore, invece, mi fa piangere."
    )


def _tipico(gino: Gino, nome: str, watt: int) -> str:
    prezzo = gino.misure.prezzo_energia
    if prezzo is None:
        return "Non posso fare il conto: mi manca il prezzo dell'energia."
    euro = watt / 1000 * prezzo
    costo = f"{num(euro)} € l'ora" if euro >= 0.01 else "meno di un centesimo l'ora"
    coda = (
        "Bella cara: usala poco." if nome.startswith("una stufetta")
        else "Roba da poco, ma se non serve spegni." if watt <= 150
        else "Per fortuna di solito resta acceso poco."
    )
    return f"{nome[:1].upper()}{nome[1:]} consuma di solito circa {num(watt, 0)} W: dalla rete sono {costo}. {coda}"


def _al_colpo(gino: Gino, frase: str, kwh: float, ogni: str) -> str:
    if (prezzo := gino.misure.prezzo_energia) is None:
        return f"{frase}."
    euro = kwh * prezzo
    costo = f"circa {num(euro)} €" if euro >= 0.01 else "meno di un centesimo"
    return f"{frase}: dalla rete sono {costo} {ogni}."


def _freddo(gino: Gino) -> str:
    m = gino.misure
    inizio = scegli(gino, "freddo", (
        "Prima il maglione, poi il termostato.",
        "Una coperta costa una volta sola.",
        "Prova con due giri di corsa intorno al tavolo: scaldano e sono gratis.",
    ))
    if m.minima_protetta is None:
        return inizio
    fine = (
        "Manca ancora un po'."
        if m.minima_protetta < m.obiettivo - 0.3
        else "Se non ti basta, alza la temperatura desiderata nella mia pagina. Io guardo dall'altra parte."
    )
    return (
        f"{inizio} In casa ci sono {num(m.minima_protetta, 1)} °C e ne hai chiesti "
        f"{num(m.obiettivo, 1)}. {fine}"
    )


# ---------- il tempo ----------


def _quale_giorno(q: str, oggi: date) -> tuple[date, str]:
    if re.search(r"\bdopodomani\b|dopo domani", q):
        return oggi + timedelta(days=2), "Dopodomani"
    if re.search(r"\bdomani\b", q):
        return oggi + timedelta(days=1), "Domani"
    for i, nome in enumerate(GIORNI):
        if re.search(rf"\b{nome}\b", q) and (tra := (i - oggi.weekday()) % 7):
            return oggi + timedelta(days=tra), NOMI_GIORNI[i].capitalize()
    return oggi, "Oggi"


def _del_giorno(previsioni: list[dict[str, Any]], giorno: date) -> dict[str, Any] | None:
    for p in previsioni:
        quando = dt_util.parse_datetime(str(p.get("datetime")))
        if quando and dt_util.as_local(quando).date() == giorno:
            return p
    return None


def _piove(p: dict[str, Any] | None) -> bool:
    return bool(p) and (
        p.get("condition") in BAGNATO or (p.get("precipitation_probability") or 0) >= 50
    )


async def async_meteo(gino: Gino, q: str) -> str:
    """Il tempo di adesso o dei prossimi giorni, dal meteo di Home Assistant."""
    if (stato := gino.meteo()) is None:
        return (
            "Il meteo non ce l'ho: aggiungilo a Home Assistant e poi sceglilo nelle mie "
            "impostazioni. Nel frattempo guarda dalla finestra, è gratis."
        )
    oggi = dt_util.now().date()
    giorno, nome = _quale_giorno(q, oggi)
    previsto = _del_giorno(await gino.async_previsioni(stato.entity_id), giorno)
    if giorno != oggi:
        return _prossimi(gino, q, previsto, nome)

    a = stato.attributes
    unita = a.get("temperature_unit", "°C")
    voci = [TEMPO.get(stato.state, stato.state)]
    if (gradi := a.get("temperature")) is not None:
        voci.append(f"{num(gradi, 1)} {unita}")
    if (umidita := a.get("humidity")) is not None:
        voci.append(f"umidità {num(umidita, 0)}%")
    if (vento := a.get("wind_speed")) is not None:
        voci.append(f"vento {num(vento, 0)} {a.get('wind_speed_unit', 'km/h')}")
    testo = f"Fuori adesso: {', '.join(voci)}."
    bagnato = stato.state in BAGNATO
    if re.search(r"\bstend", q):
        return f"{testo} {_stendere(bagnato or _piove(previsto))}"
    if re.search(r"vesto|copro|metto", q):
        return f"{testo} {_vestiti(gradi if unita == '°C' else None, bagnato or _piove(previsto))}"
    if not bagnato and _piove(previsto):
        return f"{testo} Più tardi però può piovere: porta l'ombrello, ricomprarlo costa."
    if re.search(r"ombrell|piov|piogg", q):
        if bagnato:
            return f"{testo} Prendi l'ombrello, quello che hai già."
        if previsto:
            return f"{testo} Per oggi non è prevista pioggia: l'ombrello può riposare."
    return f"{testo} {_battuta_tempo(gino, stato.state)}"


def _prossimi(gino: Gino, q: str, p: dict[str, Any] | None, nome: str) -> str:
    if p is None:
        return f"{nome}? Le previsioni di quel giorno non le ho, e inventare non è da me."
    voci = [TEMPO.get(p.get("condition"), p.get("condition") or "tempo incerto")]
    alta, bassa = p.get("temperature"), p.get("templow")
    if alta is not None and bassa is not None:
        voci.append(f"da {num(bassa, 0)} a {num(alta, 0)} gradi")
    elif alta is not None:
        voci.append(f"fino a {num(alta, 0)} gradi")
    if prob := p.get("precipitation_probability"):
        voci.append(f"pioggia al {num(prob, 0)}%")
    testo = f"{nome}: {', '.join(voci)}."
    if re.search(r"\bstend", q):
        return f"{testo} {_stendere(_piove(p))}"
    if _piove(p):
        return f"{testo} Ombrello pronto, quello vecchio va benissimo."
    if p.get("condition") == "sunny" and (gino.simula or gino.opt.get(C_FV)):
        return f"{testo} Se puoi, tieni da parte la lavatrice: la fa girare il sole."
    return testo


def _stendere(bagna: bool) -> str:
    if bagna:
        return "Stendi in casa, o ti tocca rilavare tutto. E pagarlo due volte."
    return "Stendi pure fuori: l'aria è l'asciugatrice che preferisco."


def _vestiti(gradi: float | None, bagna: bool) -> str:
    if gradi is None:
        testo = "Vestiti a strati, così non sbagli."
    elif gradi < 8:
        testo = "Cappotto, sciarpa e berretto. Quello verde lo porto già io."
    elif gradi < 16:
        testo = "Una giacca ci vuole."
    elif gradi < 23:
        testo = "Una felpa leggera basta."
    else:
        testo = "Maniche corte, e si risparmia anche sul bucato."
    return testo + (" E l'ombrello." if bagna else "")


def _battuta_tempo(gino: Gino, stato: str) -> str:
    if stato == "sunny":
        return scegli(gino, "tempo", (
            "Il sole è gratis: approfittiamone.",
            "Apri le tende e tieni spente le luci." if not gino.estate
            else "Abbassa le tapparelle dal lato del sole: in casa resta fresco.",
        ))
    if stato in BAGNATO:
        return scegli(gino, "tempo", (
            "Giornata da coperta, che non consuma.",
            "Piove, e almeno l'acqua per le piante è gratis." if "rain" in stato or stato == "pouring"
            else "Meglio restare in casa: uscire costa.",
        ))
    if stato == "clear-night":
        return scegli(gino, "tempo", (
            "Le stelle fanno luce e non mandano bollette.",
            "Bella notte per spegnere tutto e guardare in su.",
        ))
    return scegli(gino, "tempo", (
        "Un tempo così così, come le mie mance.",
        "Niente di che, ma guardarlo è gratis.",
    ))
