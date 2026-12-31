# Guida di Gino

Gino guarda quanto costa scaldare casa in ogni momento e sceglie tra climatizzatori e termosifoni. D'estate rinfresca e deumidifica quando avanza il sole. È tirchio, ma non ti lascia al freddo: prima viene il caldo, poi il risparmio.

## Per cominciare

1. Lascia la modalità su **Consiglia** e guarda per qualche giorno se sei d'accordo con le sue scelte.
2. Controlla che la temperatura desiderata e i due prezzi nella scheda Adesso siano giusti.
3. Quando l'impianto fotovoltaico è attivo, inserisci i suoi sensori in Impostazioni e spegni il fotovoltaico simulato.
4. Se tutto torna, passa ad **Automatico**.

## Le tre modalità

- **Spento**: Gino non comanda nulla. I conti continuano, ma solo da guardare.
- **Consiglia**: dice cosa farebbe, senza toccare gli apparecchi.
- **Automatico**: accende e spegne davvero i climatizzatori e il termostato.

Per spegnerlo in fretta usa l'interruttore in alto nella sua pagina, oppure **Acceso** nella scheda dell'integrazione. Fanno la stessa cosa della modalità Spento. Quando lo riaccendi torna alla modalità di prima, anche Automatico. Se aveva spento lui i termosifoni, prima di spegnersi li riaccende.

Con il fotovoltaico simulato acceso Gino non comanda mai, nemmeno in Automatico: un sole finto non deve accendere climatizzatori veri.

## Le facce di Gino

La faccia si muove secondo la situazione. Se il telefono o il computer ha le animazioni disattivate, resta ferma.

- **Sorride**, dondola e fa saltare una moneta: i climatizzatori vanno quasi tutti con sole e batteria, d'inverno come d'estate.
- **Fa l'occhiolino**: convengono i climatizzatori, anche se una parte dell'energia arriva dalla rete.
- **Attento**, si guarda intorno: per ora convengono i termosifoni, oppure d'estate sta aspettando il sole.
- **Preoccupato**, suda: c'è qualcosa da controllare, oppure stai consumando più del solito.
- **Dorme**, respira piano: è spento, oppure in casa si sta bene così.

## Come decide d'inverno

Ogni minuto Gino guarda quanto producono i pannelli in quel momento e quanto è carica la batteria:

1. Toglie dal sole quello che consuma la casa, elettrodomestici compresi. Il resto è disponibile per i climatizzatori.
2. Se il sole non basta usa la batteria, e per ultima la rete.
3. Calcola quanto costa un'ora di climatizzatori e quanto costerebbe lo stesso calore a gas.
4. Sceglie, seguendo l'opzione **Quando usare i clima** in Impostazioni, Regole di decisione.

Con **Solo sole e batteria** i climatizzatori restano spenti se serve prelevare dalla rete, anche quando costerebbero meno del gas. Con **Conta solo il costo** si accendono ogni volta che costano meno, anche dalla rete.

L'energia della batteria non è sempre gratis: più è scarica, più Gino la considera cara, perché la sera andrebbe ricomprata.

## Di giorno e al buio

- **Di giorno** contano la produzione del momento e la carica della batteria. La batteria aiuta i climatizzatori solo se è almeno al 50%. Sotto, resta alla casa.
- **Al buio**, cioè quando i pannelli non producono, conta solo la batteria. Gino calcola quanta ne serve alla casa fino a un'ora e mezza dopo l'alba, in base al consumo dell'ultima ora. Ai climatizzatori dà solo quella che avanza.
- **Se non basta** i climatizzatori non prendono energia dalla rete: d'inverno tornano i termosifoni, d'estate si aspetta il sole.

Per fare il conto della notte serve la **Capacità utilizzabile della batteria**, in Impostazioni, Fotovoltaico e batteria. Finché manca, al buio Gino guarda solo la percentuale. Con **Conta solo il costo** la rete resta permessa, se costa meno del gas.

Chi è già acceso smette 5 punti più in basso, al 45%, per non accendere e spegnere di continuo. La **Carica minima da non toccare** non viene mai usata per i climatizzatori.

## Cosa fa d'estate

D'estate Gino lascia stare i termosifoni e guarda ogni climatizzatore per conto suo.

1. Legge temperatura e umidità di ogni stanza.
2. Se fa troppo caldo, da 26 °C in su, vuole **rinfrescare** fino a 25 °C. Se la temperatura va bene ma l'umidità è almeno 65%, vuole **deumidificare** e smette a 60%.
3. Di giorno accende solo se il fotovoltaico produce almeno 1500 W e se, tolti i consumi della casa, sole e batteria bastano per quel climatizzatore. Al buio accende solo se la batteria basta anche alla casa. Se basta per uno solo, comincia dalla stanza più calda.
4. Quando l'energia non basta più spegne i climatizzatori che ha acceso lui.

Se di notte non vuoi rinfrescare, spegni **Rinfresca anche al buio** in Impostazioni, Estate.

Quelli che accendi tu non li tocca. Se cambi o spegni a mano uno dei suoi, lo lascia stare per 2 ore e continua con gli altri. Il tempo minimo di 30 minuti vale per ogni climatizzatore, quindi con una nuvola lunga può restare acceso ancora un po'. Se la rete supera il limite impostato, invece, spegne subito.

Le soglie sono in Impostazioni, Estate.

### Estate o inverno

In Comandi trovi **Stagione**:

- **Automatica**: Gino fa la media di circa un giorno della temperatura esterna. Da 20 °C in su è estate, e torna inverno quando la media scende a 16 °C. Così una giornata strana non cambia nulla. Se manca la temperatura esterna, per lui è estate da giugno a settembre.
- **Inverno** o **Estate**: decidi tu, e resta così finché non la cambi.

### I sensori delle stanze

Di norma Gino legge temperatura e umidità dal climatizzatore. Puoi aggiungere un sensore della stanza per ogni climatizzatore, da **Aggiungi o modifica apparecchi**. Serve quando il climatizzatore non dà quella misura. Se vuoi che conti prima il sensore, accendi **Fidati prima di questi sensori**.

### Provarlo d'inverno

Metti Stagione su Estate e accendi il fotovoltaico simulato: compaiono anche i cursori di temperatura e umidità. Gino non comanda nulla. Alla fine rimetti Stagione su Automatica.

## Cosa fa per non darti fastidio

I valori qui sotto sono quelli di partenza. Li puoi cambiare in Impostazioni.

- Aspetta almeno 30 minuti tra un cambio e l'altro.
- Se dopo un'ora di climatizzatori la casa è più di 1,5 °C sotto la temperatura desiderata, torna ai termosifoni.
- Non usa i climatizzatori se il prelievo dalla rete supererebbe il limite impostato, all'inizio 3 kW. Metti quello del tuo contratto.
- Spegne il termostato solo quando almeno un climatizzatore è davvero partito.
- Se d'inverno cambi qualcosa a mano, si ferma per 2 ore.
- Quando lo spegni o lo rimetti su Consiglia, riaccende i termosifoni che aveva spento. D'estate spegne i climatizzatori che aveva acceso.

## Leggere la pagina

- **Un'ora di caldo, adesso**: confronta il costo dei climatizzatori con quello dello stesso calore a gas. Il risparmio si conta solo in Automatico, mentre i climatizzatori scaldano.
- **L'aria nelle stanze**: d'estate prende il posto della scheda qui sopra, con temperatura, umidità e scelta per ogni climatizzatore.
- **Cosa è acceso**: stato della caldaia, dei climatizzatori e degli elettrodomestici che hai aggiunto. Il pallino colorato vuol dire acceso. È lo stato vero, anche con il fotovoltaico simulato. La caldaia è accesa quando il termostato sta chiedendo calore.
- **Sole, casa e batteria**: produzione, consumi e carica. I valori finti sono segnati con (finto).
- **Batteria utile** e **Alla casa fino al sole**: compaiono al buio, se Gino conosce la capacità della batteria.
- **Comandi**: modalità, stagione, temperatura e prezzi. I prezzi sono quelli delle entità scelte: se li cambi qui cambiano ovunque.
- **Chiedi a Gino**: scrivi una domanda o tocca una di quelle pronte.

Nei grafici puoi toccare o passare sopra un punto per leggere il valore, oppure aprire la tabella. I consumi elettrici arrivano dal contatore, di solito con uno o due giorni di ritardo. Gli euro dei giorni passati sono calcolati con il prezzo di oggi, quindi non coincidono con la bolletta.

## Parlare con Gino

A voce Gino risponde, ma non accende e non spegne nulla. Non serve un'intelligenza artificiale: queste domande le capisce da solo, anche dette con parole un po' diverse.

- Conviene fare la lavatrice adesso? Vale anche per asciugatrice, lavastoviglie e forno.
- Quanto ho consumato ieri? Quanto ho speso questo mese? Anche oggi, negli ultimi giorni, il mese scorso, solo gas o solo elettricità.
- Quanto costa scaldare adesso?
- Perché hai scelto i termosifoni?
- Quanto ho risparmiato?
- La batteria basta fino a domattina?
- Quanta batteria c'è? Quanto produce il fotovoltaico?
- Che temperatura c'è in casa? Che umidità c'è?
- Cosa c'è acceso?
- Come va? Cosa sai fare?
- Dammi lo stato della casa. Come posso risparmiare?
- Quanto costa la corrente?
- Che tempo fa? Domani piove? Come mi vesto? Posso stendere fuori?
- Posso aprire le finestre?
- Quanto costa tenere accesa la stufetta? Vale anche per phon, ferro da stiro, televisore, computer, frigorifero e altri. I consumi sono valori tipici, non misurati a casa tua.
- Dammi un trucco. Dimmi una curiosità.
- Come stai? Raccontami una battuta. Quanti anni hai? Sei tirchio? E altre chiacchiere: provalo.

**Come va** riguarda la casa, **come stai** riguarda lui.

Per il tempo Gino usa il meteo di Home Assistant. Di solito lo trova da solo. Per cambiarlo vai in Impostazioni, Voce di Gino, Meteo per le domande sul tempo.

Se non conosce la domanda te lo dice e ti suggerisce cosa chiedere. L'elettricità arriva dal contatore con uno o due giorni di ritardo: se il dato che chiedi manca, Gino ti dice qual è l'ultimo. Se scegli un agente in Voce di Gino, Gino lo usa solo per le domande che non conosce. Per non usarlo mai, lascia vuoto quel campo.

### Da Home Assistant

1. Vai in Impostazioni, Assistenti vocali, e aggiungi un assistente chiamato Gino.
2. Come agente di conversazione scegli **Gino il Braccino Voce**.
3. Per il riconoscimento vocale scegli **Whisper**, che è gratuito e resta in casa, oppure ChatGPT o Google. Whisper si installa come app di Home Assistant e su un computer poco potente può essere lento. Speech-to-Phrase non va bene, perché capisce solo frasi già previste.
4. Per la voce scegli quella che preferisci, per esempio Piper.
5. Apri Assist dall'app o dal browser, scegli Gino e parla. Il microfono funziona solo con l'app o con un indirizzo https.

### Da Alexa

1. In Impostazioni, Alexa, scegli gli Echo da cui vuoi chiamarlo.
2. Nell'app Alexa crea una routine: quando dici **come va Gino**, Alexa dice **Sento Gino**.
3. Di' **Alexa, come va Gino**. Alexa dice la sua frase, poi Gino risponde dallo stesso Echo.

Puoi provare anche con una domanda libera, come **Alexa, chiedi a Gino se conviene la lavatrice**. Prima di lui però può rispondere Alexa, che non lo conosce, e a volte Amazon non passa la frase a Home Assistant.

Gino può anche avvisarti da solo quando cambia decisione. Scegli gli Echo e le ore di silenzio nella stessa scheda.

## Le impostazioni

- **Fotovoltaico e batteria**: i sensori dell'impianto e i limiti della batteria.
- **Prezzi e rese**: da dove leggere i prezzi, il calore medio della caldaia e la resa dei climatizzatori. La resa giusta è nella loro scheda tecnica: quella di partenza è una stima.
- **Termostato e comfort**: quale termostato comandare e quanto può scendere la temperatura.
- **Regole di decisione**: quando usare i climatizzatori, attese e limiti.
- **Estate**: quando rinfrescare e deumidificare, e quanto sole serve.
- **Consumi per i grafici**: le fonti dei grafici giornalieri.
- **Voce di Gino (AI)**: facoltativo, l'agente che risponde alle domande che Gino non conosce, per esempio Claude, ChatGPT o Gemini.
- **Alexa**: da quali Echo puoi chiamarlo e da quali ti avvisa.
- **Pagina e barra laterale**: mostra o nasconde Gino nella barra laterale.

Climatizzatori ed elettrodomestici si aggiungono dalla prima voce dell'elenco.

Ogni voce si apre da sola: tocca **Tutte le impostazioni**, o il tasto indietro, per tornare all'elenco. Dopo una modifica premi **Salva**: finché non lo fai, nell'elenco leggi **Modifiche non salvate**. I valori che servono di rado sono in fondo, sotto **Impostazioni avanzate**.

Solo un amministratore di Home Assistant vede le impostazioni.

L'intelligenza artificiale spiega ma non comanda. Se scegli un agente, le domande che Gino non conosce e i commenti usano quel servizio e possono avere un costo.

## Mostrare o nascondere Gino nella barra laterale

L'opzione è in Impostazioni, Pagina e barra laterale. Vale per tutti gli utenti e ha effetto appena salvi. Gino continua a lavorare anche quando è nascosto.

Per aprire la pagina quando è nascosta:

- vai in Impostazioni di Home Assistant, Dispositivi e servizi, Gino il Braccino, apri il dispositivo e premi **Visita**;
- oppure scrivi l'indirizzo di Home Assistant seguito da **/gino**, e magari salvalo tra i preferiti.

Per farlo tornare nella barra usa la stessa opzione, dalla pagina oppure da **Configura** nella scheda dell'integrazione.

## Tornare a una versione precedente

1. Fai un backup e metti Gino su **Spento**.
2. In Impostazioni di Home Assistant, Marketplace, apri **Gino il Braccino**.
3. Nel menu con i tre puntini scegli **Installa un'altra versione**, poi la versione che vuoi.
4. Riavvia Home Assistant, ricarica questa pagina e riaccendi Gino.

Le impostazioni restano. Puoi scegliere tra le versioni pubblicate su GitHub.

## Se qualcosa non va

- **Gino non accende nulla**: controlla che sia in Automatico, che il fotovoltaico simulato sia spento e che non sia in pausa. Lo stato è scritto sotto i comandi.
- **Resta sempre sui termosifoni**: leggi il motivo sotto la faccia. Di solito manca sole o batteria, oppure non è ancora passato il tempo minimo.
- **Fa caldo e non rinfresca**: leggi il motivo sotto la faccia e controlla che Stagione sia estate. Se non vuoi aspettare il sole, accendi il climatizzatore a mano: Gino non lo spegne.
- **Sono in casa e ho freddo**: alza la temperatura desiderata, oppure metti Gino su Spento e usa il termostato.
- **Un apparecchio non esegue i comandi**: provalo dalla sua scheda in Home Assistant. Se non risponde nemmeno lì, il problema è il suo collegamento.
- **I grafici sono vuoti**: controlla Impostazioni, Consumi per i grafici. Quelli delle ultime 24 ore si riempiono col passare del tempo.
- **Chiedi a Gino dà un errore**: verifica che l'agente scelto in Voce di Gino funzioni per conto suo.
- **Gino non risponde da Alexa**: controlla che la routine contenga la parola Gino nella frase detta da Alexa e che l'Echo sia scelto nelle impostazioni.
- **Home Assistant si è fermato mentre andavano i climatizzatori**: i termosifoni non si riaccendono da soli. Riaccendi il termostato a mano.
