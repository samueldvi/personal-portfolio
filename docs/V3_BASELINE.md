# V3 visual and performance baseline

Snapshot: generated `public/` at commit `3f8e494` (V2), copied before V3 edits. The V3 base `cdfdede` is a squash merge with the same file tree. This is a local reference for the homepage redesign, not a production Core Web Vitals report.

## Screenshots

Screenshots are stored in [`docs/v3-screenshots/`](v3-screenshots/) as compressed WebP files; original PNG captures and raw CDP measurements remain in `/private/tmp/portfolio-v3-baseline/`.

| Viewport | Light | Dark |
| --- | --- | --- |
| Desktop, 1440 × 900 | [Before, light](v3-screenshots/en-before-desktop-light.webp) | [Before, dark](v3-screenshots/en-before-desktop-dark.webp) |
| Mobile, 390 × 844 | [Before, light](v3-screenshots/en-before-mobile-light.webp) | [Before, dark](v3-screenshots/en-before-mobile-dark.webp) |

Chrome headless screenshots were captured from a local HTTP server with theme preference set to `light` or `dark` in local storage before navigation. Computed body background was `rgb(247, 246, 242)` in light and `rgb(17, 25, 22)` in dark. Only the compressed review images are tracked in `docs/`; the deployed `public/` bundle does not include them.

## Layout findings

Chrome CDP checked `/en/`, `/en/projects/`, `/en/experience/`, `/en/contact/`, `/en/projects/governance/` and `/en/404.html` at 320, 375, 390, 768, 1024 and 1440 CSS pixels: 36 route/width combinations. None had `documentElement.scrollWidth` or `body.scrollWidth` greater than the viewport width. The sampled routes had a `<main>` element. Other languages and pages need final V3 verification.

| Width | Header height | Homepage hero height | Portrait top | Primary CTA top |
| --- | ---: | ---: | ---: | ---: |
| 320 | 112 px | 1,038 px | 757 px | 627 px |
| 375 | 60 px | 1,019 px | 626 px | 496 px |
| 390 | 60 px | 1,021 px | 628 px | 497 px |
| 768 | 77 px | 1,047 px | 543 px | 449 px |
| 1024 | 77 px | 1,104 px | 597 px | 488 px |
| 1440 | 77 px | 678 px | 149 px | 605 px |

At 320 px, the header wraps into a second row. At 390 px, the portrait only begins near the bottom of the first screen, and selected work follows the approximately 1,021 px hero. At 768–1024 px, the hero remains over 1,000 px tall because the portrait drops lower in the grid. The desktop first viewport shows projects and contact CTAs, but the CV link is in the final contact section. The navigation links to Writing while the current build has zero published articles and no article cards.

The existing typography uses self-hosted Newsreader and Manrope, fluid heading sizes, visible focus outlines, and a reduced-motion media query. Calculated contrast for principal text tokens against the base background is 16.44:1 for light ink, 7.08:1 for light muted text, 16.53:1 for dark ink and 12.88:1 for dark muted text. This token check does not replace a full component contrast audit. The hero image uses `srcset`, explicit intrinsic dimensions, eager loading and high fetch priority; the below-fold personal image is lazy loaded. Images not yet loaded in the CDP viewport scan were below-fold lazy images, so the scan alone cannot label them broken.

## Local performance sample

The same generated V2 snapshot was served from `127.0.0.1`. Chrome headless CDP disabled its HTTP cache, loaded the English homepage, waited for `document.readyState === 'complete'`, local fonts and one additional second, and read `PerformanceObserver` LCP and CLS entries. This is one unthrottled loopback sample per width; no device or network throttling, Lighthouse run, or field p75 data were collected.

| Viewport | Requests | Encoded network bytes | Observed LCP | Observed CLS |
| --- | ---: | ---: | ---: | ---: |
| 390 × 844 | 7 | 232,994 | 88 ms | 0 |
| 1440 × 900 | 6 | 232,341 | 52 ms | 0 |

These localhost timings are useful only as a reproducible comparative setup for V3; they are not claims about production LCP, INP, or Core Web Vitals. The metric details for all 36 layout checks are in the local `metrics.json` beside the screenshots.

## Snapshot tests

The tracked V2 source was exported with `git archive 3f8e494` to a separate temporary directory, with no local environment file. Its local build generated 32 HTML pages, four projects, zero articles, zero gallery items, zero moments and zero initiatives. The build was noindex because no production site URL was supplied in the temporary environment.

- `python3 -B check_site.py`: passed, including three languages, internal links/assets/anchors, 404 metadata and local SEO state.
- `python3 -B -m unittest discover -s tests -v`: 12 passed.
- `node --test tests/*.test.cjs`: 27 passed.

Cloudflare HTTP status, field performance, keyboard flow, screen-reader behavior and 200% zoom need final preview/browser verification after the V3 implementation.
