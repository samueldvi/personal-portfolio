# Portfolio release

Cloudflare Pages serves `public/` from `main` at `https://samuelokotako.com`. Do not deploy the `editorial/` admin or `fashion-book/` as part of this site. Use a reviewed pull request; do not merge on a failed gate.

## Build and verification

```sh
CF_PAGES=1 CF_PAGES_BRANCH=main SITE_URL=https://samuelokotako.com python3 -B build_pages.py
CF_PAGES=1 CF_PAGES_BRANCH=main SITE_URL=https://samuelokotako.com python3 -B check_site.py
python3 -B tools/test_build_modes.py
python3 -B tools/check_public_safety.py
python3 -B tools/test_public_safety.py
python3 -B -m unittest discover -s tests -v
node --test tests/*.test.cjs
git diff --check
```

Confirm the generated `public/` diff and GitHub Actions checks, including Gitleaks. Review newly published media, repository links, rights and text manually. Only approved content belongs in `content/` registries. `SITE_URL` alone cannot enable indexing: `site_config.py` also requires the Pages `main` build variables. Preview and local output contain page-level `noindex`, no canonical/hreflang or sitemap, and a preview `X-Robots-Tag: noindex`. This does not protect private files from access.

## CV privacy gate

The current branch publishes no CV. The three corrected IT/EN/FR PDFs and LaTeX drafts remain outside the repository until Samuel approves them. Before restoring CV links, check each one-page A4 PDF visually, extractable text (`pdftotext`), link targets (`pdfinfo -url`), the approved email, location, language levels and the absence of phone, home address and signature. Add only the three approved Data Engineer PDFs to `assets/cv/`, register their SHA-256 values in `content/documents.json` and regenerate. `check_public_safety.py` and `check_site.py` must pass. Do not copy private drafts to a preview. Older PDFs removed from this branch remain retrievable from Git history and may remain on the live deployment until a separately approved release; a history rewrite or cache purge needs a separate decision.

## Preview and production HTTP checks

On the latest preview commit and again after an authorized production deployment, verify `/`, `/it/`, `/en/`, `/fr/`, a case study, Contact, an unknown localized URL, `robots.txt`, `sitemap.xml`, CSS, JavaScript and media. Unknown URLs must return HTTP 404. Preview must return `noindex` and must not serve private PDFs or editorial data. Production pages need self-canonical URLs, reciprocal IT/EN/FR hreflang, localized titles and descriptions, Open Graph images, JSON-LD matching visible content, and a sitemap containing only published routes. The neutral root is a language gateway; localized URLs must remain directly accessible.

The generated `_headers` supplies `nosniff`, a referrer policy, restricted browser permissions, clickjacking protection and HSTS for the exact host only. The enforced CSP uses hashes for generated inline scripts and permits the Formspree fetch and form action. Check actual response headers and the browser console on the preview, including themes, search, dialogs, embedded media and contact flow. Do not add `includeSubDomains` or preload without a separate domain audit.

`GA4_MEASUREMENT_ID` is optional and currently unset. When a real ID is supplied, the generator includes a localized consent panel and an external Google tag only on the approved production build; a visitor must allow analytics before the tag loads. Verify the consent flow, network requests and privacy copy before activating it. Preview builds stay free of analytics even if an ID is configured. Do not put an invented ID in Cloudflare settings.

Measure Lighthouse mobile under recorded conditions and compare LCP, CLS and Performance with the project targets; use field data at the 75th percentile for real LCP, INP and CLS. Automated accessibility scores do not replace keyboard, zoom, contrast and screen-reader checks. To request Google indexing, the owner must verify `samuelokotako.com` in Search Console, submit `https://samuelokotako.com/sitemap.xml`, and inspect representative localized URLs. This step requires Search Console access; the existence of a sitemap does not prove indexing. Do not change DNS for verification without approval.

## Contact and rollback

The contact form submits POST `FormData` to `https://formspree.io/f/xgaappab`, with `Accept: application/json`, validation, honeypot and an email link. A single nonsensitive real test must confirm the HTTP response, Formspree dashboard and destination inbox before claiming delivery. Do not log message contents. If the release fails, revert the release commit through a pull request and redeploy the last verified `main` revision; recheck SEO, headers and 404 on the served domain. Do not change DNS as a rollback shortcut.
