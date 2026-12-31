# Gino il Braccino

**L'assistente tirchio per Home Assistant.** Hai i climatizzatori, i termosifoni a gas e magari il fotovoltaico. Quale conviene accendere cambia di ora in ora, ma chi ha voglia di fare i conti tutto il giorno? Gino sì. Guarda sole, batteria, consumi e prezzi, sceglie come scaldare casa e ti spiega perché. D'estate la rinfresca con il sole che avanza. È tirchio, ma non ti lascia al freddo.

![La pagina di Gino: convengono i climatizzatori](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/pagina.png)

*Tutte le immagini usano dati di esempio.*

## Cosa fa

- **Confronta i costi ogni minuto.** Calcola quanto costa un'ora di caldo con i climatizzatori e quanto costa lo stesso calore a gas.
- **Usa prima il sole.** Toglie dalla produzione quello che consuma la casa, elettrodomestici compresi, poi considera la batteria e per ultima la rete.
- **Segue la tua regola.** In partenza usa i climatizzatori solo con sole e batteria, senza prelevare dalla rete. Se preferisci, puoi fargli contare soltanto il costo.
- **Sa quando è buio.** Di giorno guarda la produzione del momento e la carica della batteria. Quando i pannelli si fermano calcola se la batteria basta alla casa fino al mattino, e ai climatizzatori dà solo quella che avanza.
- **D'estate rinfresca gratis, o quasi.** Legge temperatura e umidità di ogni stanza e accende i climatizzatori, per rinfrescare o deumidificare, solo quando bastano sole e batteria.
- **Consiglia o comanda.** All'inizio dice solo cosa farebbe. Quando ti fidi, in Automatico accende e spegne climatizzatori e termostato.
- **Protegge il comfort.** Se i climatizzatori non bastano torna ai termosifoni, e se cambi qualcosa a mano si fa da parte per un po'.
- **Risponde alle domande**, scritte o a voce, da Home Assistant e da Alexa. Non serve un abbonamento a un'intelligenza artificiale.
- **Si prova senza impianto.** Con il fotovoltaico simulato sposti tre cursori e vedi come cambia idea. Finché è acceso non comanda nulla.

## Una faccia per ogni situazione

![Le cinque facce di Gino](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/facce.gif)

Le facce sono animate: Gino fa saltare una moneta, si guarda intorno, suda o dorme. Basta uno sguardo per capire come va. Sotto la faccia trovi il motivo della scelta, con i numeri.

![Gino consiglia i termosifoni, con il tema scuro](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/termosifoni.png)

## D'estate paga il sole

Fa troppo caldo, o l'aria è troppo umida? Gino aspetta che bastino sole e batteria, poi accende, stanza per stanza. Quando non bastano più spegne quelli che ha acceso lui. I tuoi non li tocca.

![Gino d'estate: rinfresca il soggiorno e deumidifica la camera](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/estate.png)

## I conti, giorno per giorno

Nella scheda Grafici vedi l'elettricità prelevata, le ore di caldaia, il costo di un'ora di caldo nelle ultime 24 ore e chi conveniva in ogni momento.

![I grafici di Gino](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/grafici.png)

## Chiedilo a lui

*Conviene fare la lavatrice adesso? Quanto ho speso questo mese? Come posso risparmiare?* Gino risponde con i dati di casa. Se non sa una cosa lo dice, invece di inventarla.

![Una domanda a Gino e la sua risposta](https://raw.githubusercontent.com/lucaprv/gino-il-braccino/main/docs/chiedi.png)

Se vuoi fargli anche domande libere puoi collegare un agente come Claude, ChatGPT o Gemini. È facoltativo: l'AI spiega, ma le decisioni le prendono i conti.

## Cosa serve

- Home Assistant 2026.12 o successivo.
- Un termostato che comanda i termosifoni e almeno un climatizzatore che scalda, entrambi già in Home Assistant.
- Il prezzo dell'elettricità e il costo di un'ora di caldaia, anche inseriti a mano.
- Per usarlo in Automatico, i sensori del fotovoltaico. La batteria è facoltativa.

Tutti i testi sono in italiano.

## Installazione

HACS non va installato: dalla 2026.11 è dentro Home Assistant e si chiama Marketplace.

1. Vai in **Impostazioni > Marketplace** e in alto a destra scegli **Add from link** (Aggiungi da link).
2. Scrivi `https://github.com/lucaprv/gino-il-braccino` e conferma. La prima volta ti chiede di collegare un account GitHub con un codice.
3. Apri **Gino il Braccino** nell'elenco e premi **Install**.
4. Se Home Assistant lo chiede, riavvia. Poi vai in **Impostazioni > Dispositivi e servizi > Aggiungi integrazione** e scegli **Gino il Braccino**.

### Se avevi copiato la cartella a mano

Le impostazioni non sono nella cartella, quindi non si perdono.

1. Fai un backup di Home Assistant.
2. **Non** eliminare Gino da Dispositivi e servizi e non cancellare la cartella.
3. Segui i passi da 1 a 3 qui sopra: il Marketplace sostituisce i file della cartella `custom_components/gino_il_braccino`.
4. Riavvia Home Assistant. Non serve aggiungere di nuovo l'integrazione.
5. Apri la pagina di Gino e controlla modalità, prezzi e apparecchi. Se sembra vecchia, ricaricala con Ctrl+F5.

Da quel momento non copiare più i file a mano.

### Aggiornamenti

Le nuove versioni compaiono in **Impostazioni > Aggiornamenti**. Il Marketplace controlla i repository aggiunti da link all'avvio e ogni 48 ore. Dopo ogni aggiornamento Home Assistant va riavviato.

### Tornare a una versione precedente

1. Fai un backup di Home Assistant e metti Gino su **Spento**, così lascia climatizzatori e termosifoni in ordine.
2. Vai in **Impostazioni > Marketplace** e apri **Gino il Braccino**.
3. Nel menu con i tre puntini scegli **Installa un'altra versione** (Install another version) e poi la versione.
4. Riavvia Home Assistant, ricarica la pagina di Gino con Ctrl+F5 e riaccendilo.

Le impostazioni restano. Le funzioni nate dopo la versione scelta spariscono, e tornano quando aggiorni di nuovo. Puoi scegliere tra le versioni pubblicate su GitHub, nella pagina Releases.

Home Assistant continuerà a proporti l'aggiornamento. Se non lo vuoi, aprilo e premi **Salta**.

## Prima configurazione

| Campo | Cosa mettere |
| --- | --- |
| Termostato dei termosifoni | l'entità `climate` che comanda la caldaia |
| Climatizzatori | uno o più climatizzatori che possono scaldare |
| Prezzo energia | un'entità in €/kWh, per esempio un aiutante Numero |
| Costo gas per ora | un'entità in €/h: quanto costa un'ora di caldaia accesa |
| Potenza utile media della caldaia | il calore medio in kW mentre brucia |
| Temperatura esterna | il meteo o un sensore |

### Costo del gas e potenza della caldaia

Parti dal gas che la caldaia consuma in un'ora di accensione, in Smc/h. Si ricava dal contatore e dalle ore di accensione.

- Costo per ora = Smc/h × prezzo di uno Smc.
- Potenza utile media in kW = Smc/h × 9,6 × rendimento (circa 1 per una caldaia a condensazione).

Con 1 Smc/h, 1 €/Smc e rendimento 1 sono 1 €/h e 9,6 kW. Usa lo stesso consumo per entrambi i conti, non la potenza massima di targa.

### Ore di caldaia

Per vedere quanto gas hai usato, scegli in **Consumi per i grafici** un sensore che conta le ore di caldaia accesa oggi e riparte da zero ogni notte. Senza, Gino funziona lo stesso ma non mostra i consumi di gas.

## Le tre modalità

- **Spento**: Gino non tocca nulla. I sensori continuano a mostrare i conti.
- **Consiglia** (all'inizio è così): dice cosa farebbe, senza comandare.
- **Automatico**: accende e spegne davvero climatizzatori e termostato.

L'interruttore **Acceso** (`switch.gino_il_braccino_acceso`, nella scheda dell'integrazione e in alto nella pagina) mette Gino su Spento. Quando lo riaccendi torna alla modalità di prima.

Finché l'interruttore **Fotovoltaico simulato** è acceso Gino non comanda nulla, nemmeno in Automatico: un sole finto non deve accendere climatizzatori veri. All'inizio è acceso. Per provarlo, sposta i cursori di produzione, consumo casa e batteria e guarda come cambiano Decisione e Motivo: in simulazione la risposta è immediata, senza il tempo minimo tra un cambio e l'altro.

## Come decide d'inverno

Ogni minuto:

1. Toglie dal sole il consumo della casa, elettrodomestici compresi. Quello che resta va ai clima, poi si usa la batteria, poi la rete.
2. Calcola quanto costa un'ora di clima. L'energia della batteria piena costa zero (o quanto ti pagano l'immissione); più la batteria è scarica, più il suo costo si avvicina al prezzo della rete, perché di notte andrebbe ricomprata.
3. Calcola quanto costerebbe lo stesso calore a gas: calore dei clima diviso la potenza della caldaia, per il costo di un'ora di caldaia.
4. Sceglie, secondo l'opzione **Quando usare i clima** in Configura > Regole di decisione. Con **Solo sole e batteria** (predefinita) i clima non si accendono se servono più di 200 W dalla rete. Con **Conta solo il costo** si accendono ogni volta che costano meno del gas, anche dalla rete.

### Giorno, notte e batteria

- La batteria aiuta i climatizzatori solo dal 50% di carica in su, di giorno e di notte. Chi è già acceso continua fino al 45%. Il valore si cambia in Configura > Fotovoltaico e batteria.
- Quando i pannelli producono meno di 50 W per Gino è buio. Se conosce la **capacità della batteria**, confronta i kWh utili con quelli che servono alla casa fino a un'ora e mezza dopo l'alba. Un climatizzatore parte solo se ne avanzano per almeno un'ora, e si ferma quando resta giusto quello che serve alla casa.
- Il consumo della casa è una media di circa un'ora, così una lavatrice non cambia i conti della notte.
- Senza la capacità, al buio conta solo la percentuale.

Le protezioni:

- almeno 30 minuti tra un cambio e l'altro, e media di 10 minuti su sole e consumi;
- se dopo un'ora di clima la casa è più di 1,5 °C sotto la temperatura desiderata, torna ai termosifoni;
- se il prelievo supererebbe il limite impostato (3 kW all'inizio, metti quello del tuo contratto), niente clima;
- il termostato si spegne solo dopo che almeno un clima ha confermato l'accensione;
- se cambi qualcosa a mano, Gino si ferma per 2 ore. Se spegni tutti i clima, riaccende prima i termosifoni;
- se lo metti in Consiglia o Spento, lo disattivi o lo rimuovi, riaccende i termosifoni che aveva spento.

Se Home Assistant stesso si ferma mentre il termostato è spento, nessuno lo riaccende: in quel caso va fatto a mano.

## Come decide d'estate

Ogni climatizzatore viene valutato da solo, con la temperatura e l'umidità che trasmette o con un sensore della stanza.

| | Inizia | Smette |
| --- | --- | --- |
| Rinfresca (`cool`) | da 26 °C | a 25 °C |
| Deumidifica (`dry`) | da 65% di umidità, se la stanza è almeno a 23 °C | a 60%, o sotto i 22 °C |

- Di giorno accende solo se il fotovoltaico produce almeno 1500 W e se il sole che avanza, con l'aiuto della batteria carica, copre il consumo di quel climatizzatore.
- Al buio usa solo la batteria, con le regole qui sopra. Si può vietare con **Rinfresca anche al buio** in Configura > Estate.
- Con sole per un solo climatizzatore, parte la stanza più calda.
- Se l'energia non basta più, spegne quelli che ha acceso, rispettando il tempo minimo tra un cambio e l'altro. Oltre il limite di prelievo spegne subito.
- I climatizzatori accesi a mano non vengono toccati. Quello che cambi a mano resta tuo per 2 ore, o finché è acceso.
- I termosifoni non c'entrano: il termostato resta com'è.

La stagione si sceglie con `select.gino_il_braccino_stagione` o dalla pagina. **Automatica** segue la media di circa un giorno della temperatura esterna: estate da 20 °C, inverno sotto i 16 °C. **Inverno** ed **Estate** la fissano a mano. Tutte le soglie sono in Configura > Estate.

## Impostazioni

- **Configura**: fotovoltaico e batteria, prezzi e rese, comfort, regole, estate, consumi per i grafici, voce AI, Alexa, pagina e barra laterale. Le stesse schede sono nella pagina di Gino.
- **Aggiungi climatizzatore**: uno alla volta, con sensore di potenza, consumo medio e, se vuoi, sensori di temperatura e umidità della stanza.
- **Aggiungi elettrodomestico**: un sensore di stato oppure una presa che misura i watt.

La pagina **Gino** nel menu laterale mostra consigli, grafici, impostazioni e una [guida](custom_components/gino_il_braccino/www/guida.md). Si può togliere dalla barra: resta raggiungibile da **Visita** nel suo dispositivo, oppure all'indirizzo `/gino`.

## Quando il fotovoltaico sarà attivo

1. Configura > Fotovoltaico e batteria: inserisci produzione, consumo casa e carica della batteria.
2. Controlla i due segni: di norma rete positiva vuol dire prelievo, batteria positiva vuol dire scarica.
3. Spegni **Fotovoltaico simulato**.
4. Dopo qualche giorno in Consiglia, passa ad Automatico.

## La voce di Gino

In Configura > Voce di Gino scegli l'agente AI. Vanno bene le entità AI Task (Claude, ChatGPT, Gemini, e anche Ollama, OpenRouter o LiteLLM se li installi) e gli agenti di conversazione, che coprono quasi tutti gli altri. Copilot in Home Assistant non c'è di serie: serve un'integrazione della comunità non ufficiale, [GitHub Copilot](https://tserra30.github.io/Github-Copilot-SDK-integration/), con un abbonamento a GitHub Copilot. Se usi un agente di conversazione, togligli il controllo della casa nelle sue impostazioni. Poi puoi premere **Chiedi un commento** o usare l'azione `gino_il_braccino.chiedi`. L'AI spiega e risponde, ma non comanda: le decisioni le prendono i conti. Ogni richiesta usa il tuo servizio AI e può avere un costo.

## Parlare con Gino

Gino risponde da solo, senza AI, alle domande più utili su consumi, costi ed elettrodomestici. Se hai scelto un agente AI, lo usa soltanto per le domande che non conosce. L'elenco e i passi per Home Assistant e per Alexa sono nella scheda Guida. In breve:

- Home Assistant: l'agente di conversazione si chiama **Gino il Braccino Voce** e si sceglie in un assistente vocale.
- Alexa: serve l'integrazione Alexa Devices. Gino legge le frasi che Amazon registra per ogni Echo e, quando sente il suo nome, risponde dallo stesso Echo. Amazon a volte passa la frase in ritardo o vuota: in quel caso Gino non può rispondere.
- Una vera conversazione con Alexa, senza routine, richiede una skill personale: account sviluppatore Amazon, account AWS e Home Assistant raggiungibile da Internet. Non è inclusa.

## Valori da sistemare

Questi valori di partenza sono stime, da adattare al tuo impianto: resa dei clima (3,5 con 7 °C fuori e 2,7 con 0 °C), potenza media di ogni clima (1000 W), limiti della batteria (carica 20-90%, 3000 W in carica e scarica).

## Limiti di questa versione

- D'inverno accende tutti i climatizzatori configurati o nessuno.
- D'estate non conta un risparmio in euro.
- Non usa ancora le previsioni del sole.

## Per chi sviluppa

Le prove sono in `tests/` e usano `pytest-homeassistant-custom-component`. La versione in `manifest.json` deve essere uguale al tag della release.

Idea e progetto di [@lucaprv](https://github.com/lucaprv).
