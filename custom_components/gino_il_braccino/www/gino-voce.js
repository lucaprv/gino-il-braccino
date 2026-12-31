// Cosa dice Gino e che faccia fa. Solo testo e numeri: nessun accesso alla pagina.

export const num = (v, dec = 2) =>
  v === null || v === undefined || Number.isNaN(v)
    ? "–"
    : Number(v).toLocaleString("it-IT", { minimumFractionDigits: dec, maximumFractionDigits: dec });

const media = (v) => (v.length ? v.reduce((a, b) => a + b, 0) / v.length : null);

/** Confronta un giorno con la media dei giorni precedenti. */
export function confronto(giorni) {
  if (giorni.length < 4) return null;
  const ultimo = giorni[giorni.length - 1];
  const m = media(giorni.slice(0, -1).map((g) => g.v));
  return m ? { ultimo, media: m, scarto: (100 * (ultimo.v - m)) / m } : null;
}

/**
 * d: { haFv, modalita, decisione, estate, buio, costoClima, costoGas, motivo, simulato, comanda, pausa, avvisi[], attivi[],
 *      surplus, autoconsumo, risparmioOra, risparmioOggi,
 *      prezzoEnergia, prezzoGas, oreCaldaiaOggi, luce[{t,v}] in kWh }
 */
export function voce(d) {
  const consigli = [];
  let faccia = "attento";
  let titolo;

  if (d.modalita === "spento") {
    faccia = "dorme";
    titolo = "Sono spento. Quando vuoi risparmiare, riaccendimi.";
  } else if (d.decisione === "raffresca") {
    faccia = d.autoconsumo >= 80 ? "felice" : "furbo";
    titolo = d.buio && d.autoconsumo >= 80
      ? "Un po' di fresco con la batteria che avanza."
      : d.autoconsumo >= 80
        ? "Un po' di fresco ce lo offre il sole."
        : "Ancora un po' di fresco, poi aspetto che torni il sole.";
  } else if (d.decisione === "deumidifica") {
    faccia = d.autoconsumo >= 80 ? "felice" : "furbo";
    titolo = d.buio && d.autoconsumo >= 80
      ? "Via un po' di umidità, con la batteria che avanza."
      : d.autoconsumo >= 80
        ? "Via un po' di umidità: paga il sole."
        : "Ancora un po' di aria asciutta, poi aspetto che torni il sole.";
  } else if (d.decisione === "attesa") {
    titolo = "Un po' di fresco servirebbe, ma aspetto che il sole basti.";
  } else if (d.decisione === "riposo" && d.estate) {
    faccia = "dorme";
    titolo = "In casa si sta bene così: clima spenti e portafoglio chiuso.";
  } else if (d.decisione === "riposo") {
    faccia = "dorme";
    titolo = "Fuori si sta bene: non serve scaldare. Il risparmio migliore che ci sia.";
  } else if (d.decisione === "climatizzatori") {
    const nostra = d.autoconsumo >= 80;
    faccia = nostra ? "felice" : "furbo";
    titolo =
      nostra && d.buio
        ? "Scalda coi clima: la batteria basta anche per loro."
        : nostra
        ? "Scalda coi clima: l'energia è roba nostra e il gas resta chiuso."
        : "Scalda coi clima: adesso costano meno del gas.";
  } else {
    // Se i clima costano meno, a scegliere i termosifoni è una regola e non il prezzo
    titolo =
      d.costoClima != null && d.costoGas != null && d.costoClima < d.costoGas
        ? "Per ora vado di termosifoni, anche se i clima costerebbero meno."
        : "Meglio i termosifoni, per ora.";
  }
  if (d.simulato && d.modalita !== "spento") titolo = `Facciamo finta che ci sia il fotovoltaico. ${titolo}`;

  if (d.motivo && d.modalita !== "spento" && (d.estate || d.decisione !== "riposo")) consigli.push(d.motivo);
  if (d.pausa) consigli.push("Hai cambiato qualcosa a mano: per un po' non tocco nulla.");
  if (d.avvisi?.length) {
    if (faccia !== "dorme") faccia = "preoccupato";
    consigli.push(`Controlla: ${d.avvisi.join("; ")}.`);
  }

  if (d.oreCaldaiaOggi !== null && d.oreCaldaiaOggi !== undefined && d.prezzoGas && !(d.estate && d.oreCaldaiaOggi < 0.05)) {
    const euro = d.oreCaldaiaOggi * d.prezzoGas;
    consigli.push(
      d.oreCaldaiaOggi < 0.05
        ? "Oggi la caldaia non si è quasi accesa. Così mi piace."
        : `Oggi la caldaia è rimasta accesa ${num(d.oreCaldaiaOggi, 1)} ore: finora hai speso ${num(euro)} € di gas.`
    );
  }

  const c = confronto(d.luce || []);
  if (c) {
    const giorno = new Date(c.ultimo.t).toLocaleDateString("it-IT", { day: "numeric", month: "long" });
    const euro = d.prezzoEnergia ? ` (${num(c.ultimo.v * d.prezzoEnergia)} €)` : "";
    const p = Math.round(Math.abs(c.scarto));
    const giudizio =
      p < 5
        ? "in linea con la media"
        : c.scarto > 0
          ? `${p}% più della media. Vediamo cosa è rimasto acceso`
          : `${p}% meno della media. Bravi`;
    if (c.scarto > 20 && faccia === "attento") faccia = "preoccupato";
    consigli.push(`Elettricità del ${giorno}: ${num(c.ultimo.v, 1)} kWh${euro}, ${giudizio}.`);
  }

  if (d.attivi?.length) {
    const nomi = d.attivi.join(" e ");
    consigli.push(
      d.surplus > 300
        ? `In funzione: ${nomi}. Buon momento, c'è sole che avanza${d.simulato ? " (simulato)" : ""}.`
        : `In funzione: ${nomi}.${d.haFv ? " La prossima volta, se puoi, aspetta il sole." : ""}`
    );
  } else if (d.surplus > 1000 && !d.simulato) {
    consigli.push(`Avanzano ${num(d.surplus, 0)} W di sole: è il momento giusto per una lavatrice.`);
  }

  if (d.risparmioOggi > 0.005) consigli.push(`Oggi ti ho fatto risparmiare circa ${num(d.risparmioOggi)} €.`);
  if (d.modalita === "consiglia" && !d.simulato)
    consigli.push("Per ora consiglio soltanto. In Automatico accendo e spengo io.");
  return { faccia, titolo, consigli };
}

const OCCHI = {
  furbo: '<g class="palpebre"><circle cx="48" cy="63" r="4" fill="#33211a"/></g><path d="M66 63h13" class="l"/>',
  felice: '<path d="M42 64q6-8 12 0M66 64q6-8 12 0" class="l"/>',
  attento: '<g class="palpebre"><circle cx="48" cy="63" r="4" fill="#33211a"/><circle cx="72" cy="63" r="4" fill="#33211a"/></g>',
  preoccupato:
    '<g class="palpebre"><circle cx="48" cy="65" r="4" fill="#33211a"/><circle cx="72" cy="65" r="4" fill="#33211a"/></g><path d="M41 59l11-3M79 59l-11-3" class="l" stroke-width="3"/><path d="M88 56q5 7 0 9-5-2 0-9z" fill="#8fd0f5"/>',
  dorme: '<path d="M42 63q6 5 12 0M66 63q6 5 12 0" class="l"/>',
};
const BOCCA = {
  furbo: "M53 91q7 5 14 0",
  felice: "M50 89q10 11 20 0",
  attento: "M54 92h12",
  preoccupato: "M53 94q7-6 14 0",
  dorme: "M57 92h6",
};
export const DESCRIZIONE = {
  furbo: "Gino fa l'occhiolino",
  felice: "Gino sorride",
  attento: "Gino è attento",
  preoccupato: "Gino è preoccupato",
  dorme: "Gino dorme",
};

export function disegnaGino(faccia) {
  return `<svg viewBox="0 0 120 120" role="img" aria-label="${DESCRIZIONE[faccia]}">
<rect width="120" height="120" rx="26" fill="#f08a24"/>
<circle cx="29" cy="66" r="8" fill="#e8a57e"/><circle cx="91" cy="66" r="8" fill="#e8a57e"/>
<rect x="30" y="36" width="60" height="68" rx="28" fill="#f7c6a3"/>
<path d="M26 48q2-30 34-30t34 30z" fill="#1d5c43"/><rect x="22" y="44" width="76" height="9" rx="4.5" fill="#143f2e"/>
<path d="M63 21 52 34h8l-3 9 12-14h-8z" fill="#ffd54a"/>
${OCCHI[faccia]}
<ellipse cx="60" cy="73" rx="7" ry="6" fill="#e8a57e"/>
<path d="M60 80q-10-6-20 5 12 5 20 0 8 5 20 0-10-11-20-5z" fill="#5a3422"/>
<path d="${BOCCA[faccia]}" fill="none" stroke="#8a4b35" stroke-width="3" stroke-linecap="round"/>
${faccia === "dorme" ? '<text x="96" y="30" font-size="16" font-weight="700" fill="#fff">z</text><text x="105" y="19" font-size="11" font-weight="700" fill="#fff">z</text>' : ""}
</svg>`;
}
