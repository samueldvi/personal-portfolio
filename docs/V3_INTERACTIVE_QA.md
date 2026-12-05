# Portfolio V3 — navigazione e interazioni

Verifiche locali del 5 dicembre 2026 sul V3 interattivo, ora integrato in `main` dalla PR #10. Il branch `feature/portfolio-v3-experience` conserva questi risultati durante la risoluzione della PR #11. Il build usato per il browser era `noindex`; i test non hanno inviato il form né pubblicato contenuti. La baseline V2 e il primo redesign V3 sono documentati in [V3_BASELINE.md](V3_BASELINE.md) e [V3_QA.md](V3_QA.md).

## Confronto visivo

Le immagini sono catture Chrome della prima viewport, convertite in WebP. I file sono in `docs/v3-screenshots/`, fuori da `public/`.

| Viewport e tema | V2 | Primo V3 | V3 interattivo |
| --- | --- | --- | --- |
| Desktop 1440 × 900 light | [Prima](v3-screenshots/en-before-desktop-light.webp) | [Precedente](v3-screenshots/en-after-desktop-light.webp) | ![V3 interattivo desktop light](v3-screenshots/en-interactive-desktop-light.webp) |
| Desktop 1440 × 900 dark | [Prima](v3-screenshots/en-before-desktop-dark.webp) | [Precedente](v3-screenshots/en-after-desktop-dark.webp) | ![V3 interattivo desktop dark](v3-screenshots/en-interactive-desktop-dark.webp) |
| Mobile 390 × 844 light | [Prima](v3-screenshots/en-before-mobile-light.webp) | [Precedente](v3-screenshots/en-after-mobile-light.webp) | ![V3 interattivo mobile light](v3-screenshots/en-interactive-mobile-light.webp) |
| Mobile 390 × 844 dark | [Prima](v3-screenshots/en-before-mobile-dark.webp) | [Precedente](v3-screenshots/en-after-mobile-dark.webp) | ![V3 interattivo mobile dark](v3-screenshots/en-interactive-mobile-dark.webp) |

Il ruolo Data Management è visibile subito, il ritratto reale resta nell'hero e le CTA Progetti, Contatto e CV sono nello stesso gruppo. A 390 px l'hero misura 834 px nel nuovo campione, contro 1.021 px nella baseline V2; a 1440 px misura 481 px contro 678 px. L'header contiene i controlli in 65 px a 390 px; a 320 px il contenuto richiede due righe. Le card Selected Work iniziano nella prima viewport desktop. Il copy resta distinto per progetto personale, ITS e tirocinio.

## Layout, tastiera e contenuti

Chrome headless ha visitato `/it/`, `/en/`, `/fr/`, `/en/about/`, `/en/projects/`, `/en/experience/`, `/en/contact/`, `/en/projects/governance/` e `/en/404.html` a **320, 375, 390, 768, 1024 e 1440 px**: 54 combinazioni, senza scroll orizzontale, `<main>` mancante o immagine prioritaria non caricata. Con testo al 200% è stato controllato ciascuno dei nove percorsi a 320 px, sempre senza overflow; l'header si distribuisce su più righe e raggiunge 311 px. Il rendering è stato ispezionato visivamente sulle quattro schermate EN sopra riportate.

- Menu e lingua usano `details`/`summary`; senza JavaScript il menu si apre e contiene cinque percorsi pubblici. Writing non appare perché nessun articolo è pubblicato.
- Con JavaScript, Escape chiude menu e lingua e rimette a fuoco il rispettivo `summary`. Il selettore lingua contiene tre opzioni.
- La Command Palette si apre con click, `Ctrl+K` e `Cmd+K`; la ricerca `governance` restituisce quattro risultati reali. Freccia giù sposta il focus al primo link; Escape chiude e ripristina il focus sul pulsante Search.
- Il dialogo Quick Action apre dal progetto in evidenza e si chiude con Escape. Il link diretto al case study rimane disponibile senza dialogo. La copia del link e la gestione dell'errore clipboard sono coperte dai test JavaScript.
- I test di routing verificano scelta manuale persistente, preferenze `navigator.languages`, fallback inglese, URL localizzati diretti e articoli con traduzioni parziali. L'indice globale esclude bozze e contenuti privati.
- Tema light e dark: sfondo calcolato rispettivamente `rgb(247, 246, 242)` e `rgb(17, 25, 22)`. L'automatico usa la preferenza di sistema; le catture usano le selezioni esplicite.

I controlli con screen reader e tastiera su dispositivi reali restano da completare prima di dichiarare la conformità WCAG 2.2 AA. Lighthouse automatizzato non sostituisce queste prove.

## Prestazioni di laboratorio

| Risorsa EN | Raw | Gzip, livello 9 |
| --- | ---: | ---: |
| `script.js` | 7.518 B | 2.452 B |
| `site-search.js` | 4.798 B | 1.632 B |
| `quick-actions.js` | 1.830 B | 704 B |
| `style.css` | 85.725 B | 15.234 B |
| `search-index/en.json` | 2.891 B | 1.113 B |

I tre script di navigazione, ricerca e azioni rapide pesano insieme **4.788 B gzip**, sotto il budget indicativo di 15–25 KB. L'indice è caricato soltanto quando si apre la ricerca. Nessuna libreria runtime o richiesta Supabase è stata introdotta nel sito pubblico.

Lighthouse CLI 13.7.0 ha usato il profilo mobile locale con Chrome headless, throttling simulato e server `127.0.0.1`. La prima misura Home ha registrato Performance **72** e TBT **1.617 ms** per un task Chrome di 2.057 ms marcato `Unattributable`; la ripetizione nelle stesse condizioni ha registrato **99** e TBT **0 ms**. Questa variabilità va tenuta presente nella valutazione; non attribuiamo quel task al codice del sito senza evidenza. La seconda misura Home ha dato LCP **2,10 s** e CLS **0**. Il case study governance ha dato Performance **100**, LCP **1,20 s**, TBT **0 ms**, CLS **0**. Home e case study hanno ottenuto Accessibility **100** e Best Practices **100**; Contact ha ottenuto Accessibility **100** e Best Practices **100**. Il punteggio SEO locale è 66/63 soltanto perché il build di prova è intenzionalmente `noindex` (`is-crawlable`): canonical, hreflang e sitemap del build indicizzabile sono verificati separatamente da `tools/test_build_modes.py` e `check_site.py`.

Questi punteggi non rappresentano LCP, INP o CLS al 75° percentile in produzione. La preview Pages e dati di campo richiedono controlli distinti.

## Gate automatici

- Build statica locale: 32 pagine, tre lingue; `check_site.py` superato.
- 12 test Python e 42 test JavaScript superati, compresi ricerca, routing lingua, Quick Action, Formspree e contenuti editoriali sintetici.
- `tools/test_build_modes.py`: locale/preview `noindex`, simulazione main indicizzabile e tre CV approvati superati.
- `tools/check_public_safety.py` e `tools/test_public_safety.py`: superati; l'allowlist ammette soltanto i tre JSON localizzati sotto `public/search-index/`.
- Gitleaks sul diff staged e sulla cronologia: nessun rilievo. La [PR #10](https://github.com/samueldvi/personal-portfolio/pull/10) ha superato i job GitHub `Build, tests and publication checks` e `Gitleaks history scan`; il check Cloudflare Pages ha riportato un deployment di preview riuscito.

La [preview Cloudflare](https://feature-portfolio-v3-interac.samuel-okotako.pages.dev/) è stata verificata via HTTP su 14 percorsi/asset: root, tre lingue, elenco e dettaglio progetto, Contatti, ricerca, script, CV EN e pagine di errore. Le pagine localizzate hanno `noindex` e nessun canonical; `sitemap.xml` non è disponibile nella preview. L'URL inesistente sotto `/en/` ha restituito **HTTP 404** con meta `noindex`. Il file diretto `/en/404.html` ha risposto con 308 verso il percorso normalizzato e poi 200, mentre l'URL inesistente resta 404. L'indice EN e gli script della ricerca nella preview coincidono byte per byte con l'output del commit. Chrome ha ripetuto sulla preview le 54 combinazioni percorso/larghezza, i nove controlli a testo 200%, il menu senza JavaScript, ricerca, Escape e le quattro visualizzazioni light/dark senza errori rilevati.

Il nuovo CV italiano corretto è solo una proposta privata, fuori da `public/`; [V3_CV_REVIEW.md](V3_CV_REVIEW.md) riassume le verifiche e le condizioni per un'eventuale sostituzione.
