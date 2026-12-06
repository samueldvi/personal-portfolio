# Input and trust boundaries

The public site is static. It has no application backend. Formspree owns the server-side handling of contact submissions; browser checks are usability controls and cannot authorize or validate requests sent directly to that service.

| Input | Expected value and bound | Handling and output |
| --- | --- | --- |
| Contact name, email, reason, message | Text up to 120, email up to 254, one of four reasons, message up to 10,000 characters | Native constraints and JavaScript checks; email is trimmed on blur/submission. `FormData` goes only to the configured Formspree URL. Localized errors use `textContent` and `aria-invalid`. No message is logged or stored locally. |
| Contact honeypot | Empty `_gotcha` field | Nonempty values stop the JavaScript submission. Formspree also recognizes `_gotcha`; this does not replace service-side spam controls. |
| Global and writing searches | Up to 120 characters | Accent-insensitive matching against a static index; results are created with DOM nodes and `textContent`. Search links must match exact local IT/EN/FR route syntax. |
| Project filters | One of the generated category values | Compared with card `data-category`; only visibility and a text counter change. |
| Language/theme preferences | IT/EN/FR and Auto/Light/Dark | Values are checked against known choices before use. The language gateway redirects only to a supported local route. |
| URL query and hash | Browser URL text | The gateway can preserve a query string and recognized legacy fragments on a fixed local redirect. They are never inserted into HTML. No arbitrary redirect destination is accepted. |
| Editorial body and media metadata | Published, rights-reviewed registry entries | The exporter escapes Markdown text. The static builder parses a small HTML tag set, escapes text/attributes and accepts only checked link schemes. Local media paths must resolve under `assets/`; embeds use specific HTTPS player URLs. |
| Project and external links | Canonical HTTPS GitHub repository or reviewed editorial HTTPS/mailto links | Registry URLs are validated before generation; external links use `noopener noreferrer`. Runtime embed and lightbox URLs are checked again before insertion. |
| GA4 measurement ID and consent | Optional `G-...` ID and granted/denied choice | The ID is build validated. Google code loads only on the approved `main` build after consent; page location excludes query and hash. Contact values are never read by analytics code. |

The Formspree dashboard remains a separate control point. Check its current CAPTCHA/spam, domain restriction and submission limit settings in the owner's account; this repository cannot confirm those settings or promise server-side validation. Do not send attack traffic to the service as a test.
