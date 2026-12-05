# V3 — Lighthouse mobile locale

Misura eseguita il 4 dicembre 2026 su una copia temporanea dell'output statico V3 del branch `feature/portfolio-v3-experience`, basato su `cdfdede`. I file HTML, CSS e JavaScript della copia erano identici a quelli in `public/` al termine dei tre run. Il server Python ha servito la copia da `127.0.0.1:8779`. Nessun contenuto è stato distribuito.

## Condizioni

- Lighthouse CLI 13.7.0 installato solo in `/private/tmp/portfolio-v3-lighthouse/`; Google Chrome 158.0.8127.108 in modalità headless.
- Categoria misurata: **Performance**. Profilo Lighthouse mobile, viewport 412 × 823 CSS px, device scale factor 1,75, emulazione simulata con CPU 4× più lenta, RTT 150 ms e throughput 1.638,4 Kbps.
- Una sola esecuzione per URL, con server e asset locali. I JSON integrali sono fuori dal repository in `/private/tmp/portfolio-v3-lh-{home,case,writing}.json`.
- I byte trasferiti sono quelli osservati dal server locale; compressione, cache e rete di Cloudflare possono modificarli.

| Pagina EN | Performance | FCP | LCP | Speed Index | TBT | CLS | Richieste | Byte trasferiti |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Home `/en/` | 99 | 1,20 s | 1,88 s | 1,20 s | 0 ms | 0 | 8 | 273.253 |
| Case study `/en/projects/governance/` | 100 | 1,20 s | 1,20 s | 1,20 s | 0 ms | 0 | 6 | 174.236 |
| Writing `/en/writing/` | 100 | 1,20 s | 1,20 s | 1,20 s | 0 ms | 0 | 6 | 169.840 |

Lighthouse non ha riportato errori di esecuzione o avvisi nei tre run. Il risultato della homepage supera il target locale di punteggio mobile ≥ 90 richiesto per V3. Questi sono **campioni di laboratorio su localhost**, non Core Web Vitals di campo: non misurano INP reale né il 75° percentile degli utenti, e non dimostrano prestazioni della preview o del sito in produzione. La [baseline V2](V3_BASELINE.md) usa un diverso metodo CDP non throttled; i millisecondi non sono confrontabili direttamente. Accessibilità, SEO, keyboard flow e comportamento Cloudflare richiedono i controlli separati previsti dal piano V3.
