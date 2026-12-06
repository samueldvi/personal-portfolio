# Samuel Okotako — personal portfolio

Static IT/EN/FR portfolio for documented Data Management, Data Engineering and Data Governance work, experience, education and a separate creative path. Unverified projects and editorial drafts stay outside the published routes.

**Site:** [samuelokotako.com](https://samuelokotako.com)

## Stack and structure

| Path | Purpose |
| --- | --- |
| `build_pages.py`, `site_content.py`, `site_config.py` | Shared templates, content validation and SEO modes |
| `translations/`, `content/` | Localized copy and publication registries; see [content conventions](content/README.md) |
| `style.css`, `*.js`, `assets/` | Vanilla interface, local fonts and approved media |
| `public/` | Generated Cloudflare Pages output; never edit by hand |
| `editorial/` | Separate local Supabase authoring tools, excluded from `public/` |
| `fashion-book/` | Separate unlisted preview, excluded from `public/` |
| `docs/RELEASE.md` | [Release procedure](docs/RELEASE.md) |

The shared templates generate localized Home, About, Projects, Writing, Experience, Contact and 404 pages. Writing and gallery links appear only when content is published. The site has a persistent IT/EN/FR selector, Auto/Light/Dark themes, native menu, local search and keyboard palette. The contact form posts to Formspree and provides a professional `mailto:` alternative.

## Local build and tests

```sh
python3 -B build_pages.py
python3 -B check_site.py
python3 -m http.server 8000 --directory public
```

Open `http://localhost:8000/`. The neutral root suggests a language; direct `/it/`, `/en/` and `/fr/` visits keep their chosen route. Static HTML works without JavaScript.

```sh
python3 -B tools/test_build_modes.py
python3 -B tools/check_public_safety.py
python3 -B tools/test_public_safety.py
python3 -B -m unittest discover -s tests -v
node --test tests/*.test.cjs
git diff --check
```

The CI repeats the build, route/SEO checks, Python and JavaScript tests, browser layout checks, PDF privacy checks and Gitleaks scan. Local and preview builds are `noindex`; only a Cloudflare Pages build of `main` with `SITE_URL=https://samuelokotako.com` emits canonical, hreflang and sitemap. `_headers` is generated with security headers and an enforced CSP. Optional GA4 requires a real `GA4_MEASUREMENT_ID` and visitor consent; it is inactive in previews.

The revised IT/EN/FR CVs are private drafts awaiting owner approval. This branch does not distribute PDFs or show CV download links. The former public PDFs were removed from the current tree because their contacts no longer match the approved public details; their historic Git revisions and the existing production deployment need separate review. See [release gates](docs/RELEASE.md) before publishing replacements.
