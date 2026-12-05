# Revisione privata del nuovo CV italiano

Il PDF ricevuto è un CV A4 di due pagine con testo selezionabile e collegamenti PDF. La bozza corretta è stata compilata da un nuovo sorgente LaTeX in una directory privata, **fuori dal repository e da `public/`**. La bozza è una proposta per la revisione dell'autore: `content/documents.json` e i tre CV approvati distribuiti dal sito non sono stati modificati.

Un controllo testuale dei **tre CV attualmente pubblici** ha rilevato in ciascuno un indirizzo email diverso dal nuovo contatto pubblico scelto e un numero di telefono. Non sono stati ristampati nel report i valori. I checksum del registro confermano che questi sono i PDF precedentemente approvati, ma il nuovo criterio privacy richiede una revisione separata prima di una futura sostituzione. Questa PR non aggiunge o sostituisce quei PDF.

## Correzioni applicate alla proposta

| Tema | Trattamento nella proposta |
| --- | --- |
| Spindox | Il tirocinio rimane un'esperienza professionale distinta. Nessun numero del PoC sintetico è attribuito all'azienda. |
| Periodo del tirocinio | Solo `2026`. La riconsegna del PC aziendale il 24 novembre 2026 è un indizio, non documenta la data ufficiale di conclusione. Anche la pagina Esperienza del branch è stata ridotta a `2026` nelle tre lingue. |
| Relational Data Privacy Governance | Progetto formativo personale su dati sintetici, separato da Spindox: 20 tabelle sorgente e 109 colonne inventariate, con classificazione PII, masking, pseudonimizzazione e verifiche documentate nel case study. |
| Inside Airbnb / Databricks | Team di quattro persone; contributo personale al coordinamento e soprattutto all'ingestion Bronze. Silver e Gold indicati come lavoro collettivo. Rimosso il numero di otto visualizzazioni, non verificato. |
| E-commerce e Bike Sharing | Descrizioni limitate alle implementazioni documentate; nessuna affermazione di deployment o risultato commerciale. |
| Formazione e attività | Conservati ITS Data Manager EQF 5, 110/110, Informatica UniCT in corso, I.T. Archimede 2018–2023 e partecipazione al GreenMindAI Catania Hackathon. |
| Contatti e privacy | Solo email professionale già utilizzata dal sito, Catania/Italia e collegamenti a portfolio, GitHub e LinkedIn. Esclusi telefono, indirizzo di abitazione e firma. |
| Lingue | Inglese madrelingua, italiano C1, francese B1, in sezione autonoma. |

## Verifiche della proposta

- Compilazione XeLaTeX: riuscita; una pagina A4, senza warning di impaginazione.
- Render PNG dell'intera pagina: ispezionato visivamente, senza testo tagliato o sovrapposto.
- `pdftotext`: sezioni e contenuti chiave estraibili; dati personali esclusi assenti.
- `pdfinfo -url`: collegamenti a portfolio, GitHub, LinkedIn, tre case study e `mailto:`; l'indirizzo coincide con la pagina Contatti. È stata verificata la struttura del link, **non la consegna di un messaggio email**.

## Prima di sostituire il CV pubblico

1. Verificare il periodo ufficiale del tirocinio con documentazione affidabile. Nel frattempo lasciare `2026`.
2. Far revisionare e approvare all'autore il PDF privato definitivo, inclusi contenuti e dati personali.
3. Solo dopo l'approvazione, decidere se sostituire il CV italiano pubblico e come correggere i contatti nei CV EN/FR; ricalcolare ogni checksum in `content/documents.json` e verificare le tre versioni localizzate. EN e FR non devono ricevere il PDF italiano.

Questa revisione non autorizza alcuna pubblicazione del nuovo CV.
