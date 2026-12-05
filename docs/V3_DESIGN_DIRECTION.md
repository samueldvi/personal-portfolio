# Portfolio V3 — direzione di design

Questo documento distingue i principi osservati nelle fonti dai dettagli visivi del portfolio. Le fonti sono riferimenti di metodo, non template da riprodurre. La proposta conserva il generatore statico Python, i contenuti verificati, i font locali Newsreader e Manrope, la palette verde/avorio e le tre lingue.

## Posizionamento e gerarchia

La prima schermata desktop deve rispondere senza scorrere a tre domande: chi è Samuel, che tipo di lavoro documenta e dove vedere le prove. Nome, posizionamento Data Engineering, valore espresso in termini di dati affidabili, collegamenti ai progetti, contatto e CV devono essere leggibili subito. La headline non deve attendere un'animazione per diventare comprensibile. La navigazione resta convenzionale, con stato corrente distinto dal solo colore. Su mobile la gerarchia si conserva, anche se il contenuto si distribuisce naturalmente su più schermate.

[Nielsen Norman Group](https://www.nngroup.com/articles/homepage-design-principles/) raccomanda una proposta di valore comprensibile al primo sguardo, CTA descrittive, immagine pertinente, semplicità e accesso immediato al contenuto. [Linear](https://linear.app/now/behind-the-latest-design-refresh) descrive una gerarchia che lascia il contenuto centrale in primo piano e riduce il rumore dei controlli di supporto. Per V3 questo suggerisce una navbar compatta e un hero preciso, non un'interfaccia densa di segni decorativi.

## Linguaggio visivo originale

- **Editoriale:** Newsreader dà carattere ai titoli; Manrope sostiene interfaccia e testo. Misure fluide e larghezza di lettura controllata evitano un hero monumentale ma vuoto.
- **Tecnico:** una sola microinterazione astratta può rappresentare il passaggio da dati grezzi a dati strutturati. Deve essere grafica concettuale, non un diagramma che prometta un'architettura realmente implementata.
- **Personale:** il ritratto autorizzato identifica Samuel. Le immagini dei progetti sono screenshot autentici quando disponibili; le illustrazioni CSS rimangono riconoscibili come concettuali.
- **Prove prima delle promesse:** tre progetti in evidenza mostrano problema, ruolo, stack, risultato verificabile e accesso al case study. Il tirocinio e la formazione mantengono etichette distinte.

[Brittany Chiang](https://brittanychiang.com/) usa una progressione leggibile fra presentazione, esperienza, progetti e scrittura; la lezione utile è la scansione dei contenuti, senza riprenderne il layout. [Lee Robinson](https://leerob.com/index) separa una bio concisa da note e articoli: il portfolio può offrire un accesso rapido al lavoro tecnico e tenere l'editoriale in una sezione propria, visibile solo con contenuti pubblicati. [Rauno Freiberg](https://rauno.me/craft/interaction-design) descrive interazioni che rispondono all'intento e possono essere interrotte; il suo [racconto sul sito Vercel](https://rauno.me/craft/vercel) lega motion, performance e prove con tecnologie assistive. V3 ne adotta la cura dei dettagli, non i singoli effetti.

## Interazione e accessibilità

La grafica dati non deve coprire testo, intercettare puntatore o tastiera, spostare il layout, né rimanere necessaria per capire il messaggio. Se si anima, usare trasformazioni/opacità leggere, un numero finito di cicli e un rendering statico per `prefers-reduced-motion`. Hover, focus e pressione possono dare feedback breve alle card e ai comandi, ma l'ordine del focus e la semantica dei link devono restare prevedibili. Nessun autoplay video, cursore personalizzato, scroll hijacking o transizione che trattenga l'utente.

[WCAG 2.2](https://www.w3.org/TR/WCAG22/) definisce i criteri di contrasto, ridimensionamento del testo, reflow, focus e dimensione minima dei target. Il criterio [Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions) è di livello AAA, ma offre un buon criterio progettuale per il motion non essenziale. Le [linee guida di Chrome per l'accessibilità](https://developer.chrome.com/docs/modern-web-guidance/guides/accessibility/accessibility/) privilegiano HTML nativo, landmark, nomi accessibili e gestione corretta del focus; la [navigazione responsive](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-components/navbar) richiede uno stato corrente chiaro e un menu che rimanga usabile da tastiera.

## Lingue e indicizzazione

Le versioni `/it/`, `/en/`, `/fr/` restano pagine HTML complete e indirizzabili. La scelta manuale della lingua deve avere la precedenza; il rilevamento automatico può operare soltanto sulla radice neutra `/`. La radice deve contenere link HTML visibili alle tre lingue quando JavaScript è disattivato. Nessuna pagina localizzata deve reindirizzare in base alla lingua del browser. Metadati canonical e relazioni hreflang devono rimanere reciproci e limitati alle traduzioni effettivamente disponibili; considerare `x-default` per la radice.

Questa limitazione è deliberata: [Google Search Central](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites) raccomanda URL distinti e sconsiglia i redirect automatici fra versioni linguistiche perché possono impedire accesso e scansione. La [documentazione hreflang](https://developers.google.com/search/docs/specialty/international/localized-versions) richiede URL assoluti e link di ritorno fra le varianti.

## Prestazioni e verifiche

Misurare prima e dopo con lo stesso ambiente e le stesse condizioni: dimensione trasferita, numero richieste, LCP e CLS di laboratorio, screenshot alle larghezze richieste e verifica senza JavaScript. INP e giudizio sui Core Web Vitals richiedono dati di campo sufficienti; il risultato di Lighthouse non equivale a dati reali. Confrontare anche il contenuto visibile al primo viewport e la raggiungibilità di progetti/contatto/CV. La risorsa LCP va caricata subito; immagini sotto la piega possono essere lazy. Specificare dimensioni intrinseche delle immagini per la stabilità del layout.

[web.dev](https://web.dev/articles/vitals) definisce le soglie di riferimento LCP ≤ 2,5 s, INP ≤ 200 ms e CLS ≤ 0,1 al 75° percentile dei dati di campo. Le indicazioni per [ottimizzare LCP](https://web.dev/articles/optimize-lcp) e la [guida performance di Chrome](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/performance) favoriscono la priorità delle risorse critiche, immagini moderne e script essenziali. Le soglie sono obiettivi da misurare, non risultati attribuibili al sito senza test.

## Scelte da evitare

1. Copiare composizioni, illustrazioni o animazioni dei portfolio studiati.
2. Far competere fotografia, headline, CTA e grafica dati per la stessa attenzione.
3. Animare il testo indispensabile prima che sia leggibile o bloccare la navigazione con intro/splash.
4. Inserire una sezione Writing vuota o presentare un prototipo come esito commerciale.
5. Rendere il rilevamento lingua un ostacolo all'accesso diretto o all'indicizzazione delle pagine localizzate.
6. Aggiungere librerie, canvas o effetti continui senza un beneficio dimostrato per comprensione e usabilità.

## Estensione interattiva V3

Il posizionamento pubblico principale è ora **Data Management | Data Engineering & Governance**. La homepage mantiene il nome e la proposta di valore in cima, seguiti da tre case study verificati. Le informazioni sul tirocinio, i progetti personali e quelli ITS restano distinte. La data di fine tirocinio non è documentata in modo univoco: nelle pagine del branch compare solo l'anno `2026`.

L'header usa il monogramma SO, due link prioritari a Progetti e Contatti su desktop, ricerca, un unico selettore lingua, tema e un menu secondario. I menu sono elementi HTML `details` e `summary`: rimangono utilizzabili senza JavaScript. Uno script piccolo aggiunge Escape, ripristino del focus e chiusura dopo la selezione. Il vetro è limitato a header e pannelli, con superficie opaca come fallback CSS. I target interattivi principali hanno altezza minima di 44 CSS px.

La Command Palette usa un indice JSON statico, generato separatamente per IT/EN/FR dai soli record pubblicati. Il browser carica l'indice solo all'apertura; la ricerca non invia query a servizi esterni e mostra i risultati tramite `textContent`. I risultati restano link ordinari. `Cmd/Ctrl+K`, frecce, Enter, Escape e ripristino del focus sono miglioramenti progressivi. La pagina Writing esiste come percorso stabile, ma il collegamento in menu, footer e ricerca appare soltanto nelle lingue con articoli pubblicati.

Le azioni rapide sono presenti soltanto nelle card dei tre progetti in evidenza. La navigazione principale al case study resta un link diretto; il dialogo aggiunge copia del link e, quando disponibile, accesso al repository. Nessun dialogo appare automaticamente. La sezione Help fornisce collegamenti concreti a contatti, CV, progetti, esperienza e segnalazione di problemi del sito. Il footer mostra l'anno corrente con fallback HTML generato alla build e aggiornamento locale JavaScript.

Le nuove interazioni non richiedono un framework o un servizio remoto. La verifica puntuale del rendering, dei pesi e del comportamento è registrata in `V3_INTERACTIVE_QA.md`.
