# Portfolio V3 — verifiche e confronto

La baseline è il tree V2 di `3f8e494`, identico al tree dello squash merge `cdfdede` da cui nasce il branch V3. Le misure Chrome qui sotto sono campioni locali su `127.0.0.1`, con lo stesso metodo prima e dopo. Lighthouse usa un profilo diverso ed è documentato separatamente in [V3_LIGHTHOUSE.md](V3_LIGHTHOUSE.md).

## Screenshot prima/dopo

I WebP di revisione sono in `docs/v3-screenshots/` e restano fuori dall'output `public/`.

| Vista | Prima | Dopo |
| --- | --- | --- |
| Desktop 1440 × 900, light | ![Prima, desktop light](v3-screenshots/en-before-desktop-light.webp) | ![Dopo, desktop light](v3-screenshots/en-after-desktop-light.webp) |
| Desktop 1440 × 900, dark | ![Prima, desktop dark](v3-screenshots/en-before-desktop-dark.webp) | ![Dopo, desktop dark](v3-screenshots/en-after-desktop-dark.webp) |
| Mobile 390 × 844, light | ![Prima, mobile light](v3-screenshots/en-before-mobile-light.webp) | ![Dopo, mobile light](v3-screenshots/en-after-mobile-light.webp) |
| Mobile 390 × 844, dark | ![Prima, mobile dark](v3-screenshots/en-before-mobile-dark.webp) | ![Dopo, mobile dark](v3-screenshots/en-after-mobile-dark.webp) |

La prima schermata desktop ora contiene nome, ruolo, proposta di valore, progetti, contatto, CV e l'inizio di Selected Work. Su mobile le tre azioni sono visibili nella prima schermata; il ritratto appare prima nello scorrimento. La fotografia e lo screenshot della dashboard e-commerce erano già autorizzati/verificati nel repository; gli altri visual dei progetti sono composizioni CSS astratte.

## Layout e accessibilità

Chrome headless ha esaminato `/en/`, `/en/projects/`, `/en/experience/`, `/en/contact/`, `/en/projects/governance/`, `/en/404.html`, `/it/` e `/fr/` a 320, 375, 390, 768, 1024 e 1440 px: **48 combinazioni**. Nessuna ha mostrato `scrollWidth` superiore alla viewport o immagini caricate mancanti. Lo stesso controllo con testo al **200%** ha coperto 48 combinazioni senza overflow. A 320 px il menu normale occupa due righe; al 200% può diventare molto alto, ma i controlli restano visibili e non sono tagliati. Sono state acquisite anche schermate locali del menu aperto, di Contact, della 404 e dello stato senza JavaScript.

| Larghezza | Hero prima | Hero dopo | Foto, quota iniziale prima → dopo | CTA primaria, quota iniziale prima → dopo |
| --- | ---: | ---: | ---: | ---: |
| 320 px | 1.038 px | 832 px | 757 → 606 px | 627 → 479 px |
| 375 px | 1.019 px | 792 px | 626 → 514 px | 496 → 388 px |
| 390 px | 1.021 px | 788 px | 628 → 510 px | 497 → 388 px |
| 768 px | 1.047 px | 433 px | 543 → 145 px | 449 → 382 px |
| 1024 px | 1.104 px | 456 px | 597 → 108 px | 488 → 425 px |
| 1440 px | 678 px | 481 px | 149 → 121 px | 605 → 460 px |

La navbar mobile apre sei link con `aria-expanded=true`; Escape la chiude. Con JavaScript effettivamente disabilitato prima della navigazione, i sei link restano visibili a 320 e 390 px. La scelta manuale della lingua resta disponibile. In Chrome, la root con browser italiano ha aperto `/it/`, con `de` seguito da `en` ha aperto `/en/`, e una preferenza manuale `fr` ha aperto `/fr/`; l'accesso diretto a `/en/` non è stato reindirizzato. I test unitari coprono anche storage non disponibile, articoli con traduzioni parziali e assenza di loop.

Nel campione controllato, il contrasto dei token principali contro il fondo è 16,44:1 per il testo light, 7,08:1 per il secondario light, 16,53:1 per il testo dark e 12,88:1 per il secondario dark. Con `prefers-reduced-motion: reduce`, le durate calcolate del flusso decorativo, delle card e delle sezioni sono risultate 0,00001 s. La microinterazione non porta informazioni e non copre le CTA. La navigazione da tastiera, il focus e la lettura con screen reader richiedono ancora una revisione manuale completa; questi controlli campionari non certificano WCAG 2.2 AA.

Contact mantiene `method="POST"`, endpoint Formspree e link email localizzato; il test browser non ha inviato messaggi. La 404 localizzata mostra `noindex` e link a home/progetti. Sulla [preview Cloudflare del branch](https://feature-portfolio-v3-experie.samuel-okotako.pages.dev/) un URL inesistente ha restituito **HTTP 404** con pagina `noindex`; l'accesso diretto al file `/en/404.html` restituisce invece 200, come normale file statico.

## Prestazioni prima/dopo

CDP ha disabilitato la cache, atteso il caricamento completo, i font locali e un secondo aggiuntivo; è un singolo campione per dimensione, senza throttling. I numeri non descrivono il 75° percentile né l'INP reale.

| Viewport | Richieste prima → dopo | Byte codificati prima → dopo | LCP locale prima → dopo | CLS locale |
| --- | ---: | ---: | ---: | ---: |
| 390 × 844 | 7 → 8 | 232.994 → 251.023 | 88 → 60 ms | 0 → 0 |
| 1440 × 900 | 6 → 7 | 232.341 → 250.370 | 52 → 40 ms | 0 → 0 |

L'immagine autentica della dashboard aggiunge una richiesta e circa 18 kB al campione iniziale; è caricata lazy ed è sotto l'hero. La homepage HTML EN passa da 13.526 a 11.079 byte raw. Il CSS passa da 12.201 a 13.505 byte gzip e lo script condiviso da 2.322 a 2.481 byte gzip. Non sono state introdotte librerie runtime né richieste a Supabase sul sito pubblico. [Lighthouse mobile locale](V3_LIGHTHOUSE.md) ha misurato 99 sulla Home, 100 sul case study e 100 su Writing, in un profilo emulato documentato.

## Gate automatici e limiti

- Build statica: 32 pagine, tre lingue; `check_site.py` verifica link, asset, anchor, SEO, 404 e CV.
- 12 test Python e 37 test JavaScript passano, compresi contenuti editoriali, form e dieci casi di routing lingua.
- `tools/test_build_modes.py`: modalità locale e preview noindex, simulazione produzione con canonical/hreflang/sitemap, controllo dei tre CV.
- `tools/check_public_safety.py` e `tools/test_public_safety.py`: superati.
- Gitleaks locale sul diff staged e sulla cronologia: nessun rilievo; CI GitHub: build/test e Gitleaks superati sul commit `9380290`.
- Preview Cloudflare sul commit `9380290`: deployment riuscito. In una verifica HTTP di 15 percorsi, root e pagine IT/EN/FR/case study/contact/writing hanno risposto 200; asset CSS/JS e CV EN 200; URL inesistente e sitemap di preview 404. Le pagine servite hanno `noindex`, senza canonical fittizi, e gli header Pages riportano `X-Robots-Tag: noindex`. Il test HTTP non esegue JavaScript; il routing è stato provato separatamente in Chrome.

Restano da misurare i Core Web Vitals di campo su traffico reale e da completare una revisione manuale screen reader. Il comportamento di Formspree non è stato testato con un messaggio reale in questa fase. Nessun contenuto è stato pubblicato su `main`.
