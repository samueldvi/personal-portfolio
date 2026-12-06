"""SEO settings for the approved public release.

Only a Cloudflare Pages build of main may produce indexable HTML. Local builds
and builds from every other branch remain noindex, even with SITE_URL set.
"""
import os
import re

CANONICAL_ORIGIN = 'https://samuelokotako.com'
SITE_URL = (os.environ.get('SITE_URL') or CANONICAL_ORIGIN).strip().rstrip('/')
PUBLISHED_BRANCH = 'main'
INDEXING_ENABLED = all((
    SITE_URL == CANONICAL_ORIGIN,
    os.environ.get('CF_PAGES') == '1',
    os.environ.get('CF_PAGES_BRANCH') == PUBLISHED_BRANCH,
))

# Analytics is optional and runs only on the approved production build after consent.
GA4_MEASUREMENT_ID = (os.environ.get('GA4_MEASUREMENT_ID') or '').strip()
if GA4_MEASUREMENT_ID and not re.fullmatch(r'G-[A-Z0-9]{6,20}', GA4_MEASUREMENT_ID):
    raise ValueError('GA4_MEASUREMENT_ID must have the format G- followed by 6–20 letters or digits')
ANALYTICS_ENABLED = bool(GA4_MEASUREMENT_ID) and INDEXING_ENABLED
