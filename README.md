# Samuel Okotako — portfolio personale

Sito personale di Samuel Okotako. Presenta progetti documentati di Data Engineering, Data Management e Data Governance, esperienza e formazione, e un percorso creativo distinto. Machine Learning è descritto come area di formazione; i progetti non verificati restano fuori dal sito.

**Sito pubblico:** [samuelokotako.com](https://samuelokotako.com)

## Tecnologie e funzionalità

Python (sola libreria standard) genera HTML statico da template condivisi, registri `content/` e dizionari IT/EN/FR. L'interfaccia usa CSS e JavaScript vanilla, font locali e immagini responsive. Cloudflare Pages pubblica la cartella `public/`; Formspree gestisce il modulo di contatto.

- Pagine e case study completi in italiano, inglese e francese, con selezione manuale della lingua.
- Tema Auto/Light/Dark, navigazione accessibile con menu nativo, pagina 404 localizzata e layout responsive.
- Ricerca globale da indice statico localizzato, con Command Palette `Cmd/Ctrl+K`; azioni rapide facoltative sulle card dei case study.
- Tre CV Data Engineer approvati, uno per lingua, disponibili sotto `/cv/`.
- Canonical, hreflang, sitemap e Open Graph in produzione; preview e build locali `noindex`.
- Il percorso Scritti è predisposto nelle tre lingue; il link di navigazione e l'indice globale lo mostrano solo nelle lingue con articoli pubblicati. Galleria, Life & Moments e iniziative appaiono nella navigazione solo con contenuti pubblicabili.

## Architettura

| Percorso | Funzione |
| --- | --- |
| `build_pages.py`, `site_content.py`, `site_config.py` | Template, validazione delle traduzioni e modalità SEO |
| `translations/it.json`, `en.json`, `fr.json` | Copy localizzato e case study |
| `content/` | Registri di progetti, media, documenti e contenuti editoriali; [convenzioni](content/README.md) |
| `style.css`, `script.js`, `site-search.js`, `quick-actions.js`, `contact-form.js` | Design system, navigazione, ricerca locale, azioni rapide e invio del modulo |
| `assets/` | Font, immagini e tre PDF approvati |
| `public/` | Output generato e distribuito; non modificare manualmente |
| `editorial/` | Migrazione Supabase, pannello amministrativo isolato ed export di revisione; non distribuito nel sito pubblico |
| `fashion-book/` | Preview separata e non indicizzabile, senza fotografie reali; non copiata in `public/` |
| `docs/RELEASE.md` | [Controlli di rilascio e produzione](docs/RELEASE.md) |

Le verifiche dell'integrazione V2 e i limiti ancora aperti sono documentati in [docs/V2_INTEGRATION_STATUS.md](docs/V2_INTEGRATION_STATUS.md). Il pannello editoriale resta separato dal sito pubblico.

La direzione visiva V3 e le misure prima/dopo sono in [docs/V3_DESIGN_DIRECTION.md](docs/V3_DESIGN_DIRECTION.md), [docs/V3_BASELINE.md](docs/V3_BASELINE.md), [docs/V3_QA.md](docs/V3_QA.md) e [docs/V3_INTERACTIVE_QA.md](docs/V3_INTERACTIVE_QA.md). La homepage presenta tre case study documentati, poi esperienza e formazione; mostra gli articoli solo se pubblicati nella lingua corrente. La proposta di correzione del nuovo CV italiano rimane privata ed è descritta senza dati sensibili in [docs/V3_CV_REVIEW.md](docs/V3_CV_REVIEW.md).

Gli stessi componenti producono `/it/`, `/en/` e `/fr/`, inclusi `/about/`, `/projects/`, `/experience/`, `/contact/` e tre case study per lingua. `content/projects.json` contiene anche bozze escluse dall'output. Il PoC di Data Governance usa dati sintetici ed è separato dal tirocinio Spindox. Le evidenze e le lacune dei progetti sono annotate in [content/CASE_STUDY_AUDIT.md](content/CASE_STUDY_AUDIT.md).

## Avvio locale

```sh
python3 -B build_pages.py
python3 -B check_site.py
python3 -m http.server 8000 --directory public
```

Apri `http://localhost:8000/`. Con JavaScript attivo, soltanto la root neutra `/` inoltra alla lingua scelta manualmente, alla prima lingua supportata del browser oppure a `/en/`. Senza JavaScript la root mantiene tre link HTML; le pagine localizzate non cambiano lingua automaticamente. Modifica dizionari, registri o template sorgente e rigenera `public/`; non editare le pagine generate.

## Test automatici

```sh
python3 -B build_pages.py
python3 -B check_site.py
python3 -B tools/test_build_modes.py
python3 -B tools/check_public_safety.py
python3 -B tools/test_public_safety.py
python3 -B -m unittest discover -s tests -v
node --test tests/*.test.cjs
git diff --check
```

La CI su pull request verso `main` ripete build e test, controlla il drift dell'output e scansiona la cronologia con Gitleaks. Non esegue il deploy. Il controllo automatico non sostituisce la revisione di contenuti, diritti e accessibilità. La procedura completa è in [docs/RELEASE.md](docs/RELEASE.md).

## Pubblicazione e SEO

Il dominio canonico è `https://samuelokotako.com`. La produzione Cloudflare Pages usa `main` e distribuisce solo `public/`. `site_config.py` abilita canonical, hreflang, sitemap e indicizzazione soltanto con `SITE_URL` canonico, `CF_PAGES=1` e `CF_PAGES_BRANCH=main`; build locali e preview restano `noindex`. `_redirects` contiene due regole 301 esatte dai vecchi URL `/assets/cv/` ai PDF sotto `/cv/`. Le 404 localizzate non usano rewrite catch-all. Configurazione, verifiche HTTP e passaggi di rilascio sono in [docs/RELEASE.md](docs/RELEASE.md).

## Contenuti, privacy e limiti

Il repository GitHub è pubblico e deve contenere solo codice, documentazione e materiali intenzionalmente pubblicabili. File riservati e report di sicurezza dettagliati restano fuori da Git; `noindex` e `.gitignore` non rendono sicuro un file già tracciato.

Per aggiungere progetti, articoli, media e traduzioni segui [content/README.md](content/README.md). Il generatore copia nell'output soltanto gli asset referenziati da contenuti pubblicati. Le immagini del ritratto e del teatro hanno autorizzazione e credito dell'autore; foto di gruppo o aziendali restano escluse senza consenso. I font Newsreader e Manrope sono distribuiti localmente con licenza SIL OFL 1.1 in `assets/fonts/`.

Il form usa POST verso Formspree con `FormData`, validazione e honeypot; senza JavaScript mantiene l'invio HTML. I test verificano il comportamento del codice, **non** la consegna delle email. Restano da controllare con un solo invio reale dashboard, destinazione, protezione antispam e recapito. Il contenuto dei messaggi non viene salvato dal sito in `localStorage` o analytics. Le istruzioni operative sono in [docs/RELEASE.md](docs/RELEASE.md).

Restano in bozza Bank Loan Approval Prediction e il dettaglio del radar Arduino finché le prove richieste non sono disponibili. Il case study «Analisi dei dati Airbnb con Databricks» presenta il progetto ITS di gruppo, l’architettura documentata e il contributo personale al coordinamento e all’ingestion. I notebook, i dataset e le dashboard non sono pubblicati. I link ai repository dei case study saranno aggiunti dopo la verifica della pubblicabilità. I PDF hanno link HTML accessibili; la mancanza di tag strutturali nei PDF è un limite del documento.
