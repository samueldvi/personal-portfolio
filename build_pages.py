#!/usr/bin/env python3
"""Build dependency-free, localized static pages from structured content.

Canonical metadata and indexing require an explicit approved Pages build.
Local and preview builds remain noindex even when SITE_URL is populated.
"""
from html import escape
from html.parser import HTMLParser
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.parse import quote
import hashlib
import base64
import json
import re
import shutil
from site_config import SITE_URL, INDEXING_ENABLED, GA4_MEASUREMENT_ID, ANALYTICS_ENABLED
from site_content import CONTENT, EXTRA, CASE_STUDIES, LANGS

ROOT = Path(__file__).resolve().parent
CONTACT_EMAIL = 'samuel.okotako.work@gmail.com'
GITHUB_URL = 'https://github.com/samueldvi'
LINKEDIN_URL = 'https://www.linkedin.com/in/okotako-samuel-44492620b'
OUTPUT = ROOT / 'public'
BASE_ROUTES = ('home', 'about', 'projects', 'experience', 'contact')
ORIGIN = SITE_URL if INDEXING_ENABLED else ''
if SITE_URL:
    parsed = urlsplit(SITE_URL)
    if parsed.scheme != 'https' or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
        raise ValueError('SITE_URL must be an HTTPS origin without a path, query or fragment')


def h(value):
    return escape(str(value), quote=True)


def json_for_html_script(value):
    """Keep JSON-LD data from closing its HTML script element."""
    return (json.dumps(value, ensure_ascii=False)
            .replace('<', '\\u003c').replace('>', '\\u003e')
            .replace('&', '\\u0026').replace('\u2028', '\\u2028')
            .replace('\u2029', '\\u2029'))


def media_sources_from_srcset(value):
    return [candidate.strip().split()[0] for candidate in value.split(',') if candidate.strip()]


def load_registry(name):
    value = json.loads((ROOT / 'content' / f'{name}.json').read_text(encoding='utf-8'))
    if not isinstance(value, list):
        raise ValueError(f'content/{name}.json must contain a list')
    return value


ALL_PROJECTS = load_registry('projects')
PROJECTS = [item for item in ALL_PROJECTS if item.get('status', 'published') == 'published']
PROJECT_VISUALS = json.loads((ROOT / 'content' / 'project_visuals.json').read_text(encoding='utf-8'))
HOME_MEDIA = json.loads((ROOT / 'content' / 'home_media.json').read_text(encoding='utf-8'))
ITS_MODULES = load_registry('its_modules')
PROJECT_DETAILS = [item for item in PROJECTS if item.get('detail') == 'published']
ARTICLES = [item for item in load_registry('articles') if item.get('status') == 'published' and item.get('visibility', 'public') == 'public']
GALLERIES = [item for item in load_registry('galleries') if item.get('status') == 'published']
MOMENTS = [item for item in load_registry('moments') if item.get('status') == 'published']
DOCUMENTS = [item for item in load_registry('documents') if item.get('status') == 'published']
INITIATIVES = [item for item in load_registry('initiatives') if item.get('status') == 'published']
FONT_ASSETS = (
    '/assets/fonts/newsreader-latin-400.woff2',
    '/assets/fonts/manrope-latin-variable.woff2',
    '/assets/fonts/OFL-Newsreader.txt',
    '/assets/fonts/OFL-Manrope.txt',
)
SOCIAL_IMAGE = '/assets/social/samuel-okotako-data-engineering-portfolio-og.png'
SITE_ASSETS = (*FONT_ASSETS, '/assets/favicon.svg', SOCIAL_IMAGE)


def slug(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
        raise ValueError(f'Invalid URL slug: {value!r}')
    return value


def article_date(item, lang):
    return item['translations'][lang].get('date', item['date'])


def valid_iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return False
    try:
        return datetime.fromisoformat(value).date().isoformat() == value
    except ValueError:
        return False


def safe_embed_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
        invalid = parsed.scheme != 'https' or parsed.username or parsed.password or parsed.port or parsed.query or parsed.fragment
    except ValueError:
        return False
    if invalid:
        return False
    return bool((parsed.hostname == 'www.youtube-nocookie.com' and re.fullmatch(r'/embed/[A-Za-z0-9_-]{11}', parsed.path))
                or (parsed.hostname == 'player.vimeo.com' and re.fullmatch(r'/video/[0-9]+', parsed.path)))


def safe_article_href(value):
    if not isinstance(value, str) or not value or len(value) > 2048 or '\\' in value or any(ord(char) < 32 for char in value):
        return False
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme == 'https':
        return bool(parsed.hostname) and not parsed.username and not parsed.password and port in (None, 443)
    if parsed.scheme == 'mailto':
        return bool(re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', parsed.path)) and not parsed.query and not parsed.fragment
    return parsed.scheme == '' and parsed.netloc == '' and value.startswith('/') and not value.startswith('//')


def validate():
    if not isinstance(HOME_MEDIA, dict) or set(HOME_MEDIA) != {'portrait', 'projects', 'creative'} or not isinstance(HOME_MEDIA['projects'], dict):
        raise ValueError('content/home_media.json needs portrait, projects and creative slots')
    for slot, media in [('portrait', HOME_MEDIA['portrait']), ('creative', HOME_MEDIA['creative']), *HOME_MEDIA['projects'].items()]:
        if media is None:
            continue
        if slot not in ('portrait', 'creative') and slot not in {item['id'] for item in PROJECTS}:
            raise ValueError(f'Unknown home media project: {slot}')
        rights = media.get('rights') or {}
        if media.get('status') != 'approved' or rights.get('status') != 'approved' or not rights.get('basis') or not rights.get('credit'):
            raise ValueError(f'Home media {slot} needs documented publication approval')
        if not isinstance(media.get('width'), int) or not isinstance(media.get('height'), int) or min(media['width'], media['height']) < 1:
            raise ValueError(f'Home media {slot} needs positive dimensions')
        if not media.get('src') or not all((media.get('alt') or {}).get(lang) for lang in LANGS):
            raise ValueError(f'Home media {slot} needs fallback source and localized alt text')
        if slot == 'creative' and not all((media.get('caption') or {}).get(lang) for lang in LANGS):
            raise ValueError('Creative home media needs localized captions')
        for key in ('avif_srcset', 'webp_srcset', 'srcset'):
            for candidate in media_sources_from_srcset(media.get(key, '')):
                media_file(candidate)
        media_file(media['src'])
    if len(ITS_MODULES) != 28 or [item.get('number') for item in ITS_MODULES] != list(range(1, 29)):
        raise ValueError('The verified ITS register must contain 28 ordered modules')
    for item in ITS_MODULES:
        if not item.get('name') or not re.fullmatch(r'(?:[0-9]|10)/10|IDONEO', item.get('grade','')):
            raise ValueError('Invalid official ITS module name or grade')
    project_ids = [slug(item['id']) for item in ALL_PROJECTS]
    if len(project_ids) != len(set(project_ids)):
        raise ValueError('Duplicate project ID')
    if set(PROJECT_VISUALS) != {item['id'] for item in PROJECTS}:
        raise ValueError('Project visuals must match published projects')
    for item in ALL_PROJECTS:
        if item.get('status', 'published') not in ('draft', 'published') or item.get('detail') not in ('draft', 'published'):
            raise ValueError(f'Invalid project publication state: {item["id"]}')
        if item.get('status') == 'draft' and item.get('detail') != 'draft':
            raise ValueError(f'Unpublished project cannot have a published detail: {item["id"]}')
        if item in PROJECTS:
            visual = PROJECT_VISUALS[item['id']]
            if visual.get('kind') not in ('flow', 'screenshot', 'concept') or not visual.get('evidence'):
                raise ValueError(f'Invalid visual for {item["id"]}')
            if item.get('detail') == 'published' and (not isinstance(visual.get('steps'), list) or len(visual['steps']) < 2):
                raise ValueError(f'Missing documented process for {item["id"]}')
            if visual['kind'] == 'flow' and item.get('detail') != 'published':
                labels = visual.get('labels') or {}
                if not all(isinstance(labels.get(lang), list) and len(labels[lang]) == len(visual.get('steps', [])) for lang in LANGS):
                    raise ValueError(f'Missing localized process labels for {item["id"]}')
            if visual['kind'] == 'screenshot':
                media = visual.get('media') or {}
                rights = media.get('rights') or {}
                if rights.get('status') != 'licensed' or not all(rights.get(key) for key in ('license', 'basis', 'credit')):
                    raise ValueError(f'Screenshot rights need a documented license: {item["id"]}')
                if not all(media.get(key) for key in ('src', 'webp_srcset', 'license_file', 'width', 'height')) or not all((media.get('alt') or {}).get(lang) for lang in LANGS):
                    raise ValueError(f'Incomplete screenshot metadata: {item["id"]}')
                if min(media['width'], media['height']) < 1:
                    raise ValueError(f'Invalid screenshot dimensions: {item["id"]}')
                for source in (media['src'], media['license_file'], *media_sources_from_srcset(media['webp_srcset'])):
                    media_file(source)
        if item.get('github'):
            link = urlsplit(item['github'])
            if (link.scheme != 'https' or link.netloc != 'github.com'
                    or not re.fullmatch(r'/[A-Za-z0-9-]+/[A-Za-z0-9._-]+/?', link.path)
                    or link.query or link.fragment):
                raise ValueError(f'Project {item["id"]} needs a valid public GitHub repository URL')
        for lang in LANGS:
            if item.get('detail') == 'published':
                case = CASE_STUDIES[lang].get(item['id'])
                if not case or any(not case.get(key) for key in ('context','problem','goal','responsibility','technologies','architecture','decisions','results','limits')):
                    raise ValueError(f'Incomplete {lang} case study for {item["id"]}')
                if not isinstance(case['decisions'], list) or not all(part.get('heading') and part.get('text') for part in case['decisions']):
                    raise ValueError(f'Invalid technical decisions for {item["id"]}')
                if not isinstance(case['results'], list) or not all(part.get('label') and part.get('detail') for part in case['results']):
                    raise ValueError(f'Invalid verified results for {item["id"]}')
                if not all(case.get(key) for key in ('diagram_title', 'diagram_note', 'diagram_steps', 'checks')) or len(case['diagram_steps']) != len(PROJECT_VISUALS[item['id']]['steps']):
                    raise ValueError(f'Incomplete localized architecture diagram for {item["id"]}')
            content = item['translations'][lang]
            required = ('name', 'type', 'teaser', 'context', 'problem', 'approach', 'outcome', 'tech')
            if item.get('detail') == 'published':
                required += ('home_role',)
            for key in required:
                if not content.get(key):
                    raise ValueError(f'Missing {lang} {key} for project {item["id"]}')
    if len({item['slug'] for item in ARTICLES}) != len(ARTICLES):
        raise ValueError('Duplicate article slug')
    if len({item['slug'] for item in GALLERIES}) != len(GALLERIES):
        raise ValueError('Duplicate gallery slug')
    for item in ARTICLES:
        slug(item['slug'])
        for key in ('date','languages','categories','image','translations'):
            if key not in item:
                raise ValueError(f'Article {item["slug"]} lacks {key}')
        languages = item['languages']
        if not isinstance(languages, list) or not languages or len(languages) != len(set(languages)) or not set(languages) <= set(LANGS):
            raise ValueError(f'Article {item["slug"]} needs one or more supported languages')
        if not valid_iso_date(item['date']):
            raise ValueError(f'Article {item["slug"]} needs ISO date YYYY-MM-DD')
        if not isinstance(item['categories'], list) or not item['categories']:
            raise ValueError(f'Article {item["slug"]} needs categories')
        if item['image']:
            media = item['image']
            if not all(media.get(key) for key in ('src','width','height','alt')):
                raise ValueError(f'Article {item["slug"]} has incomplete image metadata')
            rights = media.get('rights') or {}
            if rights.get('status') != 'approved' or not rights.get('basis') or not rights.get('credit'):
                raise ValueError(f'Article {item["slug"]} needs documented image publication rights')
            if not all(isinstance(media[key], int) and media[key] > 0 for key in ('width', 'height')):
                raise ValueError(f'Article {item["slug"]} needs positive image dimensions')
            if not all(media['alt'].get(lang) for lang in languages):
                raise ValueError(f'Article {item["slug"]} needs localized image alt text')
            for source in (media['src'], *media_sources_from_srcset(media.get('srcset', ''))):
                media_file(source)
        for lang in languages:
            for key in ('title','description'):
                if not item['translations'][lang].get(key):
                    raise ValueError(f'Article {item["slug"]} lacks {lang} {key}')
            if not valid_iso_date(article_date(item, lang)):
                raise ValueError(f'Article {item["slug"]} has an invalid {lang} publication date')
            article_body(item, lang)
    for item in GALLERIES:
        slug(item['slug'])
        rights = item.get('rights') or {}
        if rights.get('status') != 'approved' or not rights.get('basis') or not rights.get('credit'):
            raise ValueError(f'Published gallery item {item["slug"]} lacks approved, documented rights')
        for key in ('author','category','kind','media','translations'):
            if not item.get(key):
                raise ValueError(f'Gallery item {item["slug"]} lacks {key}')
        for lang in LANGS:
            for key in ('title','description','alt'):
                if not item['translations'][lang].get(key):
                    raise ValueError(f'Gallery item {item["slug"]} lacks {lang} {key}')
        media = item['media']
        if item['kind'] not in ('image','video','embed') or not all(media.get(x) for x in ('width','height')):
            raise ValueError(f'Gallery item {item["slug"]} has incomplete media dimensions')
        if item['kind'] in ('image','video') and not media.get('src'):
            raise ValueError(f'Gallery item {item["slug"]} needs a local media source')
        if item['kind'] in ('video','embed') and not media.get('poster'):
            raise ValueError(f'Video/embed {item["slug"]} needs a poster')
        if item['kind'] == 'embed':
            if not safe_embed_url(media.get('url')):
                raise ValueError(f'Embed {item["slug"]} needs a supported HTTPS player URL')
    if len({item['slug'] for item in MOMENTS}) != len(MOMENTS):
        raise ValueError('Duplicate moment slug')
    for item in MOMENTS:
        slug(item['slug'])
        if item.get('category') not in EXTRA['it']['moment_categories']:
            raise ValueError(f'Moment {item["slug"]} needs a supported editorial category')
        if item.get('context') not in ('personal', 'group', 'company'):
            raise ValueError(f'Moment {item["slug"]} needs a context')
        approval = item.get('approval') or {}
        if approval.get('owner') is not True:
            raise ValueError(f'Moment {item["slug"]} needs explicit owner publication approval')
        if item['context'] in ('group', 'company') and approval.get('people') is not True:
            raise ValueError(f'Moment {item["slug"]} needs confirmation for identifiable people')
        if item['context'] == 'company' and approval.get('organization') is not True:
            raise ValueError(f'Moment {item["slug"]} needs organization publication permission')
        rights = item.get('rights') or {}
        if rights.get('status') != 'approved' or not rights.get('basis') or not rights.get('credit'):
            raise ValueError(f'Moment {item["slug"]} lacks approved, documented rights')
        media = item.get('media') or {}
        if not all(media.get(key) for key in ('small', 'small_width', 'medium', 'medium_width', 'large', 'width', 'height')):
            raise ValueError(f'Moment {item["slug"]} needs responsive media and dimensions')
        if not all(isinstance(media[key], int) and media[key] > 0 for key in ('small_width', 'medium_width', 'width', 'height')):
            raise ValueError(f'Moment {item["slug"]} needs positive image dimensions')
        if not (media['small_width'] <= media['medium_width'] <= media['width']):
            raise ValueError(f'Moment {item["slug"]} has inconsistent image widths')
        if not all(str(media[key]).endswith('.webp') for key in ('small', 'medium', 'large')):
            raise ValueError(f'Moment {item["slug"]} must use optimized WebP variants')
        for lang in LANGS:
            content = item['translations'][lang]
            if not all(content.get(key) for key in ('title', 'caption', 'alt')):
                raise ValueError(f'Moment {item["slug"]} needs {lang} title, caption and alt')
    if len({item['slug'] for item in INITIATIVES}) != len(INITIATIVES):
        raise ValueError('Duplicate initiative slug')
    for item in INITIATIVES:
        slug(item['slug'])
        if not item.get('category'):
            raise ValueError(f'Initiative {item["slug"]} needs a category')
        for lang in LANGS:
            if not all(item['translations'][lang].get(key) for key in ('title','summary')):
                raise ValueError(f'Initiative {item["slug"]} needs {lang} title and summary')
    for item in DOCUMENTS:
        slug(item['slug'])
        if not item.get('file') or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', item.get('updated', '')):
            raise ValueError(f'Document {item["slug"]} needs file and updated date')
        approval = item.get('approval') or {}
        if approval.get('owner') is not True or approval.get('privacy_reviewed') is not True:
            raise ValueError(f'Document {item["slug"]} needs explicit owner and privacy approval')
        source = item.get('source', item['file'])
        if item.get('kind') == 'cv':
            language = item.get('language')
            filename = f'Samuel_Okotako_Data_Engineer_{str(language).upper()}.pdf'
            if language not in LANGS or item['file'] != f'/cv/{filename}' or source != f'/assets/cv/{filename}':
                raise ValueError(f'CV {item["slug"]} needs its matching localized public and source paths')
            if not re.fullmatch(r'[0-9a-f]{64}', item.get('sha256', '')):
                raise ValueError(f'CV {item["slug"]} needs the approved PDF SHA-256')
        elif source != item['file']:
            raise ValueError(f'Document {item["slug"]} has an unexpected alternate source')
        if item['file'].lower().endswith('.pdf'):
            contents = media_file(source)[0].read_bytes()
            if not contents.startswith(b'%PDF'):
                raise ValueError(f'Document {item["slug"]} is not a PDF')
            if item.get('kind') == 'cv' and hashlib.sha256(contents).hexdigest() != item['sha256']:
                raise ValueError(f'CV {item["slug"]} differs from its approved PDF checksum')
        for lang in LANGS:
            if not all(item['translations'][lang].get(key) for key in ('title','description')):
                raise ValueError(f'Document {item["slug"]} needs {lang} title and description')
    cv_languages = [item['language'] for item in DOCUMENTS if item.get('kind') == 'cv']
    if cv_languages and sorted(cv_languages) != ['en', 'fr', 'it']:
        raise ValueError('Public CV requires one approved IT, EN and FR PDF')
    for source in published_media_sources():
        media_file(source)


def routes():
    result = list(BASE_ROUTES)
    result.insert(3, 'writing')
    if GALLERIES:
        result.insert(4, 'gallery')
    if MOMENTS:
        result.insert(-1, 'moments')
    if INITIATIVES:
        result.insert(-1, 'initiatives')
    return result


def path(lang, route='home', slug_value=None):
    base = f'/{lang}/'
    if route == 'home':
        return base
    base += f'{route}/'
    return base + f'{slug(slug_value)}/' if slug_value else base


def absolute(local_path):
    return ORIGIN + local_path


def early_theme():
    return '''<script>try{const choice=localStorage.getItem('portfolio-theme');if(choice==='light'||choice==='dark')document.documentElement.dataset.theme=choice}catch(_){}</script>'''


def structured_person():
    return {'@type': 'Person', '@id': absolute('/#samuel-okotako'),
            'name': 'Samuel Okotako', 'url': absolute('/en/about/'),
            'image': absolute('/assets/portrait/samuel-okotako-data-engineer-portrait.jpg'),
            'sameAs': [GITHUB_URL, LINKEDIN_URL]}


def seo_head(lang, route, title, description, slug_value=None, noindex=False, image=None, article=None):
    tags = [f'<meta name="description" content="{h(description)}">', '<meta name="color-scheme" content="light dark">']
    if ORIGIN and lang and route == 'writing' and not noindex and any(lang in item['languages'] for item in ARTICLES):
        tags.append(f'<link rel="alternate" type="application/rss+xml" title="Samuel Okotako — Writing" href="{h(absolute(path(lang,"writing")+"feed.xml"))}">')
    if noindex or not ORIGIN:
        tags.append('<meta name="robots" content="noindex, nofollow">')
    else:
        target = absolute(path(lang, route, slug_value)) if lang else absolute('/')
        tags.append(f'<link rel="canonical" href="{h(target)}">')
        if lang:
            for code in (article['languages'] if article else LANGS):
                tags.append(f'<link rel="alternate" hreflang="{code}" href="{h(absolute(path(code, route, slug_value)))}">')
            if route == 'home':
                tags.append(f'<link rel="alternate" hreflang="x-default" href="{h(absolute("/"))}">')
        else:
            for code in LANGS:
                tags.append(f'<link rel="alternate" hreflang="{code}" href="{h(absolute(path(code)))}">')
            tags.append(f'<link rel="alternate" hreflang="x-default" href="{h(absolute("/"))}">')
    tags += [f'<meta property="og:title" content="{h(title)}">', f'<meta property="og:description" content="{h(description)}">', f'<meta property="og:type" content="{"article" if article else "website"}">', '<meta property="og:site_name" content="Samuel Okotako">']
    if lang:
        locale = {'it':'it_IT', 'en':'en_US', 'fr':'fr_FR'}[lang]
        tags.append(f'<meta property="og:locale" content="{locale}">')
    if ORIGIN and not noindex:
        target = absolute(path(lang, route, slug_value)) if lang else absolute('/')
        tags.append(f'<meta property="og:url" content="{h(target)}">')
    if ORIGIN and not noindex:
        share_image = image if article and image else SOCIAL_IMAGE
        image_url = absolute(share_image)
        image_alt = article['image']['alt'][lang] if article and image else 'Samuel Okotako — Data Management, Data Engineering & Governance'
        tags.extend((
            f'<meta property="og:image" content="{h(image_url)}">',
            f'<meta property="og:image:alt" content="{h(image_alt)}">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{h(title)}">',
            f'<meta name="twitter:description" content="{h(description)}">',
            f'<meta name="twitter:image" content="{h(image_url)}">',
        ))
        if share_image == SOCIAL_IMAGE:
            tags.extend(('<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">'))
    if ORIGIN and lang and not noindex:
        graph = []
        if route == 'home':
            graph = [structured_person(), {'@type': 'WebSite', '@id': absolute('/#website'),
                     'name': 'Samuel Okotako', 'url': absolute('/'),
                     'inLanguage': list(LANGS), 'about': {'@id': absolute('/#samuel-okotako')}}]
        elif route == 'about':
            graph = [structured_person(), {'@type': 'ProfilePage', '@id': absolute(path(lang, route) + '#profile'),
                     'url': absolute(path(lang, route)), 'inLanguage': lang,
                     'mainEntity': {'@id': absolute('/#samuel-okotako')}}]
        elif slug_value and route in ('projects', 'writing'):
            page_url = absolute(path(lang, route, slug_value))
            if route == 'projects':
                project = next(item for item in PROJECT_DETAILS if item['id'] == slug_value)
                leaf_title = project['translations'][lang]['name']
                parent_title = CONTENT[lang]['nav'][2]
            else:
                leaf_title = article['translations'][lang]['title']
                parent_title = EXTRA[lang]['writing_nav']
            graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': CONTENT[lang]['nav'][0], 'item': absolute(path(lang))},
                {'@type': 'ListItem', 'position': 2, 'name': parent_title, 'item': absolute(path(lang, route))},
                {'@type': 'ListItem', 'position': 3, 'name': leaf_title, 'item': page_url}]})
        if article:
            entry = {'@type': 'Article', 'headline': article['translations'][lang]['title'],
                     'datePublished': article_date(article, lang),
                     'description': article['translations'][lang]['description'],
                     'inLanguage': lang, 'mainEntityOfPage': absolute(path(lang, 'writing', article['slug'])),
                     'author': {'@id': absolute('/#samuel-okotako')}}
            if image:
                entry['image'] = absolute(image)
            graph.extend((structured_person(), entry))
        if graph:
            data = {'@context': 'https://schema.org', '@graph': graph}
            tags.append(f'<script type="application/ld+json">{json_for_html_script(data)}</script>')
    return '\n  '.join(tags)


ICONS = {
    'home': '<path d="m3 10 9-7 9 7v10H3z"/><path d="M9 20v-6h6v6"/>',
    'about': '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 5-7 8-7s7 2 8 7"/>',
    'projects': '<rect x="3" y="4" width="8" height="7" rx="1"/><rect x="13" y="4" width="8" height="7" rx="1"/><rect x="3" y="13" width="8" height="7" rx="1"/><rect x="13" y="13" width="8" height="7" rx="1"/>',
    'writing': '<path d="M5 3h10l4 4v14H5z"/><path d="M15 3v5h4M8 12h8M8 16h8"/>',
    'experience': '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
    'contact': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
    'search': '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/>',
    'language': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-3 3-4 6-4 9s1 6 4 9M12 3c3 3 4 6 4 9s-1 6-4 9"/>',
    'theme': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.5 1.5m11.2 11.2 1.5 1.5M19.1 4.9l-1.5 1.5M6.4 17.6l-1.5 1.5"/>',
    'menu': '<path d="M4 6h16M4 12h16M4 18h16"/>',
    'resume': '<path d="M5 3h10l4 4v14H5z"/><path d="M15 3v5h4M8 12h8M8 16h6"/>',
    'chevron': '<path d="m6 9 6 6 6-6"/>',
}


def icon(name):
    return f'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def navigation(lang, current_route=None):
    c = {**CONTENT[lang], **EXTRA[lang]}
    names = dict(zip(BASE_ROUTES, c['nav']))
    names.update(writing=c['writing_nav'], gallery=c['gallery_nav'], moments=c['moments_nav'], initiatives=c['initiatives_nav'])
    links = []
    for route in routes():
        if route == 'writing' and not any(lang in item['languages'] for item in ARTICLES):
            continue
        current = ' aria-current="page"' if route == current_route else ''
        primary = ' data-primary="true"' if route in ('projects', 'contact') else ''
        links.append(f'<a href="{path(lang, route)}"{current}{primary}>{icon(route if route in ICONS else "projects")}<span>{h(names[route])}</span></a>')
    return ''.join(links)


def language_switch(lang, route, current=True, slug_value=None):
    c = CONTENT[lang]
    article = next((item for item in ARTICLES if route == 'writing' and item['slug'] == slug_value), None)
    language_names = {'it':'Italiano', 'en':'English', 'fr':'Français'}
    links = ''.join(f'<a href="{path(code, route, slug_value if not article or code in article["languages"] else None)}" hreflang="{code}" lang="{code}" data-language="{code}"{ " aria-current=\"page\"" if code == lang and current else ""}><span>{h(language_names[code])}</span><small>{code.upper()}</small></a>' for code in LANGS)
    return f'<details class="language-switch" id="languageSwitch"><summary aria-label="{h(c["language_label"])}: {h(language_names[lang])}">{icon("language")}<span class="language-switch__full">{h(language_names[lang])}</span><span class="language-switch__short">{lang.upper()}</span>{icon("chevron")}</summary><div class="language-switch__panel" role="group" aria-label="{h(c["language_label"])}">{links}</div></details>'


def theme_control(c):
    options = ''.join(f'<option value="{value}">{h(label)}</option>' for value,label in zip(('auto','light','dark'), c['theme_options']))
    return f'<label class="theme-control">{icon("theme")}<span class="visually-hidden">{h(c["theme_label"])}</span><select id="themeSelect" aria-label="{h(c["theme_label"])}">{options}</select></label>'


def search_index(lang):
    c = CONTENT[lang]
    extra = EXTRA[lang]
    names = dict(zip(BASE_ROUTES, c['nav']))
    names.update(writing=extra['writing_nav'], gallery=extra['gallery_nav'], moments=extra['moments_nav'], initiatives=extra['initiatives_nav'])
    descriptions = {'home': c['description'], 'about': c['about_intro'], 'projects': c['projects_intro'], 'writing': extra['writing_intro'], 'experience': c['experience_intro'], 'contact': c['contact_intro'], 'gallery': extra['gallery_intro'], 'moments': extra['moments_intro'], 'initiatives': extra['initiatives_intro']}
    entries = [{'title': names[route], 'description': descriptions[route], 'url': path(lang, route), 'type': c['search_type_page']} for route in routes() if route != 'writing' or any(lang in item['languages'] for item in ARTICLES)]
    entries.extend((
        {'title': 'Spindox', 'description': c['home_experience_intro'], 'url': path(lang, 'experience')+'#experience', 'type': c['search_type_experience']},
        {'title': c['education_title'], 'description': c['education_intro'], 'url': path(lang, 'experience')+'#education', 'type': c['search_type_education']},
        {'title': 'ITS Steve Jobs Academy', 'description': c['home_education_intro'], 'url': path(lang, 'experience')+'#education', 'type': c['search_type_education']},
        {'title': c['unict_name'], 'description': c['home_unict_intro'], 'url': path(lang, 'experience')+'#education', 'type': c['search_type_education']},
        {'title': 'I.T. Archimede', 'description': c['home_archimede_intro'], 'url': path(lang, 'experience')+'#education', 'type': c['search_type_education']},
        {'title': 'GreenMindAI Catania Hackathon', 'description': c['home_hackathon_intro'], 'url': path(lang)+'#home-hackathon', 'type': c['search_type_experience']},
    ))
    for item in PROJECTS:
        p = item['translations'][lang]
        target = path(lang, 'projects', item['id']) if item.get('detail') == 'published' else path(lang, 'projects')+'#project-'+item['id']
        entries.append({'title': p['name'], 'description': p['teaser'], 'url': target, 'type': c['search_type_case'] if item.get('detail') == 'published' else c['search_type_project']})
    for item in ARTICLES:
        if lang in item['languages']:
            p = item['translations'][lang]
            entries.append({'title': p['title'], 'description': p['description'], 'url': path(lang, 'writing', item['slug']), 'type': c['search_type_article']})
    return entries


def shell(lang, route, body, title, description, *, not_found=False, seo_noindex=False, slug_value=None, image=None, article=None, root=False):
    c = CONTENT[lang]
    depth = 0 if root else 1 if route == 'home' or not_found else 2 if not slug_value else 3
    asset_prefix = '../' * depth
    home_href = '/' if root else path(lang)
    nav = navigation(lang, route if route in routes() and not not_found else None)
    contact_script = f'<script src="{asset_prefix}contact-form.js" defer></script>' if route == 'contact' else ''
    quick_script = f'<script src="{asset_prefix}quick-actions.js" defer></script>' if route == 'home' and not not_found else ''
    analytics_active = ANALYTICS_ENABLED and not not_found and not seo_noindex
    analytics_script = '<script src="/analytics-consent.js" defer></script>' if analytics_active else ''
    project_current = ' aria-current="page"' if route == 'projects' and not not_found else ''
    contact_current = ' aria-current="page"' if route == 'contact' and not not_found else ''
    header = f'''<header class="site-header"><div class="container header-inner">
<a class="wordmark" href="{home_href}" aria-label="SO Samuel Okotako — {h(c['nav'][0])}"><span class="wordmark-mark" aria-hidden="true">S<span>O</span></span><span class="wordmark-name">Samuel <strong>Okotako</strong></span></a>
<nav class="header-primary" aria-label="{h(c['nav_label'])}"><a href="{path(lang,'projects')}"{project_current}>{h(c['nav'][2])}</a><a href="{path(lang,'contact')}"{contact_current}>{h(c['nav'][4])}</a></nav>
<div class="header-tools"><button class="search-open" id="searchOpen" type="button" aria-haspopup="dialog" aria-controls="commandPalette" aria-label="{h(c['search_label'])}">{icon('search')}<span class="visually-hidden">{h(c['search_label'])}</span></button>{language_switch(lang, route if route in routes() else 'home', current=not not_found, slug_value=slug_value)}{theme_control(c)}<details class="nav-panel" id="navPanel"><summary aria-label="{h(c['menu_label'])}">{icon('menu')}<span>{h(c['menu_label'])}</span></summary><nav aria-label="{h(c['nav_label'])}">{nav}</nav></details></div>
</div></header>'''
    search_dialog = f'''<dialog class="command-palette" id="commandPalette" aria-labelledby="searchTitle" data-index="/search-index/{lang}.json" data-empty="{h(c['search_empty'])}" data-unavailable="{h(c['search_unavailable'])}" data-count-one="{h(c['search_count_one'])}" data-count-many="{h(c['search_count_many'])}"><div class="command-palette__head"><div><p class="eyebrow">{h(c['search_kicker'])}</p><h2 id="searchTitle">{h(c['search_label'])}</h2></div><button id="searchClose" type="button" aria-label="{h(c['search_close'])}">×</button></div><label class="command-palette__label" for="siteSearch">{h(c['search_hint'])}</label><input id="siteSearch" type="search" maxlength="120" autocomplete="off" aria-controls="searchResults" placeholder="{h(c['search_placeholder'])}"><p id="searchStatus" class="command-palette__status" role="status" aria-live="polite"></p><ul id="searchResults" class="command-palette__results"></ul><p class="command-palette__keys">↑ ↓ · Enter · Esc</p></dialog>'''
    quick_dialog = ''
    if quick_script:
        quick_dialog = f'''<dialog class="quick-dialog" id="quickDialog" aria-labelledby="quickTitle"><div class="quick-dialog__head"><h2 id="quickTitle">{h(c['quick_title'])}</h2><button id="quickClose" type="button" aria-label="{h(c['quick_close'])}">×</button></div><p id="quickContext"></p><div class="quick-dialog__links"><a id="quickCase" href="{path(lang,'projects')}">{h(c['quick_case'])} ↗</a><a id="quickGithub" href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer" hidden>{h(c['quick_github'])} ↗</a><button id="quickCopy" type="button">{h(c['quick_copy'])}</button></div><p id="quickStatus" role="status" aria-live="polite" data-success="{h(c['quick_copied'])}" data-error="{h(c['quick_copy_error'])}"></p></dialog>'''
    cv_documents = {item.get('language'): item for item in DOCUMENTS if item.get('kind') == 'cv'}
    resume_link = f'<a href="{h(cv_documents[lang]["file"])}" type="application/pdf" download>{icon("resume")}{h(c["cv_download"])}</a>' if lang in cv_documents else ''
    help_section = f'''<aside class="site-help" aria-labelledby="siteHelpTitle"><div class="container site-help__inner"><div><p class="eyebrow">{h(c['help_label'])}</p><h2 id="siteHelpTitle">{h(c['help_title'])}</h2></div><nav aria-label="{h(c['help_label'])}"><a href="{path(lang,'contact')}">{icon('contact')}{h(c['help_contact'])}</a>{resume_link}<a href="{path(lang,'projects')}">{icon('projects')}{h(c['help_projects'])}</a><a href="{path(lang,'experience')}">{icon('experience')}{h(c['help_experience'])}</a><!--email_off--><a href="mailto:{h(CONTACT_EMAIL)}?subject={quote('Portfolio website issue')}">{icon('contact')}{h(c['help_issue'])}</a><!--/email_off--></nav></div></aside>'''
    year = datetime.now(timezone.utc).year
    writing_link = f'<a href="{path(lang,"writing")}">{h(EXTRA[lang]["writing_nav"])}</a>' if any(lang in item['languages'] for item in ARTICLES) else ''
    analytics_preferences = f'<button type="button" class="analytics-preferences" id="analyticsPreferences" hidden>{h(c["analytics_preferences"])}</button>' if analytics_active else ''
    analytics_panel = f'''<section class="analytics-consent" id="analyticsConsent" data-measurement-id="{h(GA4_MEASUREMENT_ID)}" aria-labelledby="analyticsTitle" hidden><h2 id="analyticsTitle">{h(c['analytics_title'])}</h2><p>{h(c['analytics_notice'])} <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">{h(c['analytics_privacy'])}</a></p><div class="analytics-consent__actions"><button type="button" id="analyticsReject">{h(c['analytics_reject'])}</button><button type="button" id="analyticsAccept">{h(c['analytics_accept'])}</button></div></section>''' if analytics_active else ''
    footer = f'''<footer class="site-footer"><div class="container footer-inner"><div class="footer-identity"><strong>Samuel Okotako</strong><span>{h(c['hero_role'])}</span></div><nav aria-label="{h(c['footer_nav_label'])}"><a href="{path(lang,'projects')}">{h(c['nav'][2])}</a>{writing_link}<a href="{path(lang,'contact')}">{h(c['nav'][4])}</a></nav><div class="footer-social"><a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">GitHub ↗</a><a href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a></div></div><div class="container footer-bottom"><span>© <span data-current-year>{year}</span> Samuel Okotako · {h(c['footer_rights'])}</span>{analytics_preferences}<a href="#main">{h(c['footer_top'])} ↑</a></div></footer>'''
    return f'''<!doctype html>
<html lang="{lang}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{h(title)}</title>
  {seo_head(lang, route, title, description, slug_value, noindex=not_found or seo_noindex, image=image, article=article)}
  {early_theme()}
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="preload" href="/assets/fonts/newsreader-latin-400.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="/assets/fonts/manrope-latin-variable.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{asset_prefix}style.css"><script src="{asset_prefix}script.js" defer></script><script src="{asset_prefix}site-search.js" defer></script>{contact_script}{quick_script}{analytics_script}
</head>
<body data-page="{h(route)}">
<a class="skip-link" href="#main">{h(c['skip'])}</a>
{header}
<main id="main">{body}</main>
{help_section}{footer}{search_dialog}{quick_dialog}{analytics_panel}
</body></html>'''


def home_visual(media, lang, kind, sizes, priority=False):
    """Render approved media, or a clearly illustrative CSS composition."""
    if media is None:
        return f'<div class="home-art home-art--{h(kind)}" aria-hidden="true"><span class="home-art__grid"></span><span class="home-art__ring"></span><span class="home-art__trace"></span><span class="home-art__monogram">SO</span></div>'
    sources = ''.join(
        f'<source type="image/{format_name}" srcset="{h(media[key])}" sizes="{h(sizes)}">'
        for format_name, key in (('avif', 'avif_srcset'), ('webp', 'webp_srcset')) if media.get(key)
    )
    srcset = f' srcset="{h(media["srcset"])}" sizes="{h(sizes)}"' if media.get('srcset') else ''
    priority_attr = ' fetchpriority="high"' if priority else ''
    loading = 'eager' if priority else 'lazy'
    return f'<picture class="home-picture">{sources}<img src="{h(media["src"])}"{srcset} width="{media["width"]}" height="{media["height"]}" alt="{h(media["alt"][lang])}" loading="{loading}" decoding="async"{priority_attr}></picture>'


def portrait_figure(lang, location):
    media = HOME_MEDIA['portrait']
    if media is None:
        return f'<div class="{location}__media">{home_visual(None, lang, "portrait", "100vw")}</div>'
    sizes = '(max-width: 639px) 100vw, (max-width: 1179px) 44vw, 32vw'
    priority = location in ('home-hero', 'about-hero')
    visual = home_visual(media, lang, 'portrait', sizes, priority=priority)
    return f'<figure class="{location}__media portrait-figure">{visual}<figcaption><small>{h(CONTENT[lang]["photo_credit"])}</small></figcaption></figure>'


def home(lang):
    c = CONTENT[lang]
    extra = EXTRA[lang]
    cv_documents = {item.get('language'): item for item in DOCUMENTS if item.get('kind') == 'cv'}
    cv_link = ''
    if set(LANGS) <= cv_documents.keys():
        cv = cv_documents[lang]
        cv_link = f'<a class="home-hero__cv" href="{h(cv["file"])}" type="application/pdf" download>{h(c["cv_download"])} <span aria-hidden="true">↓</span></a>'

    featured = []
    for index, item in enumerate(PROJECT_DETAILS[:3], 1):
        p = item['translations'][lang]
        href = path(lang, 'projects', item['id'])
        project_media = HOME_MEDIA['projects'].get(item['id'])
        if project_media is None and PROJECT_VISUALS[item['id']]['kind'] == 'screenshot':
            project_media = PROJECT_VISUALS[item['id']]['media']
        visual = home_visual(project_media, lang, item['id'], '(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw')
        featured.append(f'''<article class="home-project">
<div class="home-project__visual">{visual}</div>
<div class="home-project__body">
  <div class="home-project__meta"><span>{index:02d} / {min(3, len(PROJECT_DETAILS)):02d}</span><span>{h(p['type'])}</span></div>
  <h3>{h(p['name'])}</h3>
  <dl class="home-project__facts">
    <div><dt>{h(c['field_problem'])}</dt><dd>{h(p['problem'])}</dd></div>
    <div><dt>{h(c['home_role_label'])}</dt><dd>{h(p['home_role'])}</dd></div>
    <div><dt>{h(c['field_outcome'])}</dt><dd>{h(p['outcome'])}</dd></div>
  </dl>
  <div class="home-project__foot"><span class="home-project__stack">{h(p['tech'])}</span><div class="home-project__actions"><a class="home-project__link" href="{href}">{h(c['selected_action'])}<span class="visually-hidden">: {h(p['name'])}</span><span aria-hidden="true">↗</span></a><button type="button" class="quick-action-trigger" data-quick-url="{href}" data-quick-github="{h(item.get('github',''))}" data-quick-title="{h(p['name'])}" aria-label="{h(c['quick_open'])}: {h(p['name'])}">{icon('menu')}<span class="visually-hidden">{h(c['quick_open'])}</span></button></div></div>
</div></article>''')

    bike = next((item for item in PROJECTS if item['id'] == 'bike-sharing'), None)
    backend_link = ''
    if bike:
        bike_href = f'{path(lang, "projects")}#project-{slug(bike["id"])}'
        backend_link = f'<div class="home-featured__more"><span>{h(c["home_backend_label"])}</span><a class="text-link" href="{bike_href}">{h(bike["translations"][lang]["name"])}<span aria-hidden="true">↗</span></a></div>'

    portrait = portrait_figure(lang, 'home-hero')
    body = f'''<section class="home-hero home-section" aria-labelledby="hero-title">
<div class="container home-hero__layout">
  <div class="home-hero__copy">
    <p class="home-hero__name"><strong>Samuel Okotako</strong><span>{h(c['hero_role'])}</span></p>
    <h1 id="hero-title"><span>{h(c['hero_title'])}</span> <span class="home-hero__promise">{h(c['hero_title_follow'])}</span></h1>
    <p class="home-hero__value">{h(c['hero_value'])}</p>
    <p class="home-hero__intro">{h(c['hero_intro'])}</p>
    <div class="hero-actions"><a class="button button--solid" href="{path(lang,'projects')}">{h(c['hero_cta'])}<span aria-hidden="true">↗</span></a><a class="button button--outline" href="{path(lang,'contact')}">{h(c['hero_contact'])}</a>{cv_link}</div>
  </div>
  <div class="home-hero__visual">{portrait}<div class="home-hero__flow" aria-hidden="true"><span></span><i></i><span></span><i></i><span></span></div></div>
</div></section>
<section class="home-featured home-section section" aria-labelledby="home-featured-title"><div class="container">
  <div class="home-section-head"><div><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['selected_label'])}</p><h2 id="home-featured-title">{h(c['selected_title'])}</h2></div><div class="home-section-head__aside"><p>{h(c['selected_intro'])}</p><a class="text-link" href="{path(lang,'projects')}">{h(c['home_all_projects'])}<span aria-hidden="true">↗</span></a></div></div>
  <div class="home-projects">{''.join(featured)}</div>{backend_link}
</div></section>
<section class="home-path home-section section" aria-labelledby="home-path-title"><div class="container">
  <div class="home-section-head"><div><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['home_path_label'])}</p><h2 id="home-path-title">{h(c['home_path_title'])}</h2></div><a class="text-link" href="{path(lang,'experience')}">{h(c['home_experience_link'])}<span aria-hidden="true">↗</span></a></div>
  <div class="home-path__grid">
    <article class="home-path__card home-path__card--lead"><span class="home-path__index">01 / {h(c['experience_label'])}</span><h3>Spindox</h3><p>{h(c['home_experience_intro'])}</p></article>
    <article class="home-path__card"><span class="home-path__index">02 / {h(c['education_label'])}</span><h3>ITS Steve Jobs Academy</h3><p>{h(c['home_education_intro'])}</p></article>
    <article class="home-path__card"><span class="home-path__index">03 / {h(c['education_label'])}</span><h3>{h(c['unict_name'])}</h3><p>{h(c['home_unict_intro'])}</p></article>
    <article class="home-path__card"><span class="home-path__index">04 / {h(c['education_label'])}</span><h3>I.T. Archimede</h3><p>{h(c['home_archimede_intro'])}</p></article>
  </div><p class="home-path__note" id="home-hackathon"><strong>GreenMindAI Catania Hackathon</strong><span>{h(c['home_hackathon_intro'])}</span></p>
</div></section>'''

    published_here = sorted((item for item in ARTICLES if lang in item['languages']), key=lambda item: article_date(item, lang), reverse=True)[:2]
    if published_here:
        article_links = ''.join(f'<li><a href="{path(lang, "writing", item["slug"])}">{h(item["translations"][lang]["title"])} <span aria-hidden="true">↗</span></a></li>' for item in published_here)
        body += f'''<section class="home-writing home-section section" aria-labelledby="home-writing-title"><div class="container home-writing__layout"><div><p class="eyebrow"><span class="eyebrow-rule"></span>{h(extra['writing_nav'])}</p><h2 id="home-writing-title">{h(extra['writing_title'])}</h2><p>{h(extra['writing_intro'])}</p></div><ul>{article_links}</ul></div></section>'''

    body += f'''<section class="home-contact home-section section" aria-labelledby="home-contact-title"><div class="container home-contact__layout"><div><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['contact_label'])}</p><h2 id="home-contact-title">{h(c['home_contact_title'])}</h2><p>{h(c['home_contact_intro'])}</p></div><div class="home-contact__actions"><a class="button button--light" href="{path(lang,'contact')}#contactForm">{h(c['hero_contact'])}<span aria-hidden="true">↗</span></a><!--email_off--><a class="home-contact__email" href="mailto:{h(CONTACT_EMAIL)}">{h(CONTACT_EMAIL)}</a><!--/email_off--></div></div></section>'''
    return shell(lang, 'home', body, c['title'], c['description'], image=HOME_MEDIA['portrait']['src'] if HOME_MEDIA['portrait'] else None)


def about(lang):
    c = CONTENT[lang]
    extra = EXTRA[lang]
    steps = ''.join(f'<li><span>0{i}</span><h3>{h(title)}</h3><p>{h(text)}</p></li>' for i, (title, text) in enumerate(c['about_steps'], 1))
    documents = ''
    other_documents = [item for item in DOCUMENTS if item.get('kind') != 'cv']
    if other_documents:
        entries = ''.join(f'<li><a href="{h(item["file"])}">{h(item["translations"][lang]["title"])} ↗</a><p>{h(item["translations"][lang]["description"])}</p></li>' for item in other_documents)
        documents = f'<section class="section public-documents"><div class="container"><h2>{h(extra["documents_title"])}</h2><ul>{entries}</ul></div></section>'
    portrait = portrait_figure(lang, 'about-hero')
    languages = ''.join(f'<li>{h(item)}</li>' for item in c['about_languages'])
    body = f'''<section class="about-hero section inner-page" id="about" aria-labelledby="about-title"><div class="container about-hero__layout"><div class="about-hero__copy"><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['about_label'])}</p><h1 id="about-title">{h(c['about_title'])}</h1><p>{h(c['about_intro'])}</p></div>{portrait}</div></section>
<section class="about-method section" aria-labelledby="about-method-title"><div class="container"><div class="about-method__head"><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['about_method_label'])}</p><h2 id="about-method-title">{h(c['about_method_title'])}</h2></div><ol class="method-list">{steps}</ol></div></section>
<section class="about-languages" aria-labelledby="about-languages-title"><div class="container about-languages__layout"><h2 id="about-languages-title">{h(c['about_languages_title'])}</h2><ul>{languages}</ul></div></section>
<section class="about-beyond section" aria-labelledby="about-beyond-title"><div class="container"><div class="about-beyond__head"><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['about_beyond_label'])}</p><h2 id="about-beyond-title">{h(c['about_beyond_title'])}</h2><p>{h(c['about_beyond_intro'])}</p></div><div class="about-beyond__grid"><article><span aria-hidden="true">01</span><h3>{h(c['about_fashion_title'])}</h3><p>{h(c['about_fashion_body'])}</p></article><article><span aria-hidden="true">02</span><h3>{h(c['about_mediation_title'])}</h3><p>{h(c['about_mediation_body'])}</p></article></div></div></section>
<aside class="about-note section" aria-label="{h(c['about_note_label'])}"><div class="container"><p>{h(c['about_note_intro'])} <a href="{path(lang, 'contact')}">{h(c['about_note_link'])}</a>{h(c['about_note_close'])}</p><p class="about-note__signature">— Samuel Okotako</p></div></aside>{documents}'''
    return shell(lang, 'about', body, f'{c["about_label"]} | Samuel Okotako', c['about_intro'], image=HOME_MEDIA['portrait']['src'] if HOME_MEDIA['portrait'] else None)


def process_diagram(item, lang, compact=False):
    case = CASE_STUDIES[lang].get(item['id'])
    if not case and not compact:
        raise ValueError(f'No detailed case study for {item["id"]}')
    labels = case['diagram_steps'] if case else PROJECT_VISUALS[item['id']]['labels'][lang]
    steps = ''.join(f'<li><span class="process-diagram__number">{index:02d}</span><span>{h(label)}</span></li>' for index, label in enumerate(labels, 1))
    title = '' if compact else f'<h3>{h(case["diagram_title"])}</h3>'
    note = '' if compact else f'<figcaption>{h(case["diagram_note"])}</figcaption>'
    return f'<figure class="process-diagram{" process-diagram--compact" if compact else ""}">{title}<ol>{steps}</ol>{note}</figure>'


def project_image(item, lang, compact=False):
    media = PROJECT_VISUALS[item['id']]['media']
    image = f'<picture><source type="image/webp" srcset="{h(media["webp_srcset"])}" sizes="{h("(max-width: 760px) 100vw, 720px" if compact else "(max-width: 900px) 100vw, 880px")}"><img src="{h(media["src"])}" width="{media["width"]}" height="{media["height"]}" alt="{h(media["alt"][lang])}" loading="lazy" decoding="async"></picture>'
    if compact:
        return f'<div class="project-card__visual project-card__visual--image">{image}</div>'
    labels = EXTRA[lang]
    return f'<figure class="case-screenshot">{image}<figcaption>{h(CASE_STUDIES[lang][item["id"]]["visual_caption"])} {h(media["rights"]["credit"])} · <a href="{h(media["license_file"])}">{h(labels["case_license"])}</a></figcaption></figure>'


def project_card(item, lang, lead=False):
    c = CONTENT[lang]; p = item['translations'][lang]; project_id = slug(item['id'])
    visual = PROJECT_VISUALS[project_id]
    if item.get('detail') == 'published':
        url, cta, link_attrs = path(lang, 'projects', project_id), EXTRA[lang]['case_cta'], ''
    elif item.get('github'):
        url, cta, link_attrs = item['github'], EXTRA[lang]['case_repository'], ' target="_blank" rel="noopener noreferrer"'
    else:
        url, cta, link_attrs = f'{path(lang,"experience")}#education', c['education_link'], ''
    if visual['kind'] == 'screenshot':
        visual_markup = project_image(item, lang, True)
    elif visual['kind'] == 'flow':
        visual_markup = f'<div class="project-card__visual project-card__visual--flow">{process_diagram(item, lang, True)}</div>'
    else:
        visual_markup = f'<div class="project-card__visual project-card__visual--concept"><span aria-hidden="true" class="concept-radar"><i></i><i></i><i></i></span><span class="concept-caption">{h(c["project_visual_concept"])}</span></div>'
    details = ''
    if item.get('detail') != 'published':
        labels = [('field_context','context'),('field_problem','problem'),('field_approach','approach'),('field_outcome','outcome'),('field_tech','tech')]
        rows = ''.join(f'<div><dt>{h(c[label])}</dt><dd>{h(p[key])}</dd></div>' for label,key in labels)
        details = f'<details class="project-details"><summary>{h(c["details"])}<span aria-hidden="true">＋</span></summary><dl>{rows}</dl></details>'
    return f'''<article class="project-card{" project-card--lead" if lead else ""}" id="project-{project_id}" data-category="{h(item['category'])}"><div class="project-card__copy"><div class="project-card__top"><span class="project-index">{h(item['number'])} / {len(PROJECTS):02d}</span><span class="project-category">{h(p['type'])}</span></div><h2><a href="{h(url)}"{link_attrs}>{h(p['name'])}</a></h2><p class="project-teaser">{h(p['teaser'])}</p><dl class="project-card__summary"><div><dt>{h(c['field_problem'])}</dt><dd>{h(p['problem'])}</dd></div><div><dt>{h(c['field_approach'])}</dt><dd>{h(p['approach'])}</dd></div></dl><p class="tech-line">{h(p['tech'])}</p><a class="project-link" href="{h(url)}"{link_attrs}>{h(cta)} <span aria-hidden="true">↗</span></a></div>{visual_markup}{details}</article>'''


def projects(lang):
    c=CONTENT[lang]
    categories={item['category'] for item in PROJECTS}
    labels=dict(c['filters'])
    if not categories.issubset(labels):
        raise ValueError(f'Missing filter labels for {categories-set(labels)}')
    filters=''.join(f'<button type="button" data-filter="{h(value)}" aria-controls="projectGrid" aria-pressed="{str(value=="all").lower()}">{h(labels[value])}</button>' for value in ('all',)+tuple(x for x in labels if x!='all' and x in categories))
    cards='\n'.join(project_card(item,lang,i==0) for i,item in enumerate(PROJECTS))
    body=f'''<section class="section projects inner-page" id="projects" aria-labelledby="projects-title"><div class="container"><div class="section-intro section-intro--wide"><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c['projects_label'])}</p><h1 id="projects-title">{h(c['projects_title'])}</h1><p>{h(c['projects_intro'])}</p></div><div class="filter-bar" role="group" aria-label="{h(c['filters_label'])}">{filters}<span class="filter-count" id="filterCount" aria-live="polite" data-one="{h(c['filter_count_one'])}" data-many="{h(c['filter_count'])}">{len(PROJECTS)} {h(c['filter_count'])}</span></div><div class="project-grid" id="projectGrid">{cards}</div></div></section>'''
    return shell(lang,'projects',body,f'{c["projects_title"]} | Samuel Okotako',c['projects_intro'])


def experience(lang):
    c=CONTENT[lang]
    rows=''.join(f'<tr><th scope="row">{h(item["number"]):s}</th><td>{h(item["name"])}</td><td class="module-grade">{h(item["grade"])}</td></tr>' for item in ITS_MODULES)
    modules=f'<details class="modules" id="its-modules"><summary>{h(c["modules_summary"])}<span aria-hidden="true">＋</span></summary><div class="module-table-wrap"><table><thead><tr><th scope="col">#</th><th scope="col">{h(c["module_name"])}</th><th scope="col">{h(c["module_grade"])}</th></tr></thead><tbody>{rows}</tbody></table></div></details>'
    body=f'''<section class="section experience inner-page" id="experience" aria-labelledby="experience-title"><div class="container experience-layout"><div class="section-intro"><p class="eyebrow">{h(c['experience_label'])}</p><h1 id="experience-title">{h(c['experience_title'])}</h1><p>{h(c['experience_intro'])}</p></div><div class="experience-story"><div class="experience-story__head"><span class="experience-period">{h(c['experience_period'])}</span><h2>Spindox</h2><p>{h(c['experience_role'])}</p></div><div class="experience-story__row"><span>01</span><div><h3>{h(c['experience_actual_title'])}</h3><p>{h(c['experience_actual'])}</p></div></div></div></div></section>
<section class="section experience-projects" aria-labelledby="experience-projects-title"><div class="container experience-projects__layout"><div><p class="eyebrow">{h(c['projects_label'])}</p><h2 id="experience-projects-title">{h(c['experience_separate_title'])}</h2><p>{h(c['experience_separate'])}</p></div><a class="button button--outline" href="{path(lang,'projects')}">{h(c['home_all_projects'])}<span aria-hidden="true">↗</span></a></div></section>
<section class="section education" id="education" aria-labelledby="education-title"><div class="container"><div class="section-intro section-intro--wide"><p class="eyebrow">{h(c['education_label'])}</p><h2 id="education-title">{h(c['education_title'])}</h2><p>{h(c['education_intro'])}</p></div><div class="education-grid"><article class="education-card education-card--its"><div class="education-card__top"><span class="institution">ITS Steve Jobs Academy</span><span class="level">EQF 5</span></div><h3>{h(c['its_degree'])}</h3><p>{h(c['its_date'])}</p><div class="grade-grid"><div><strong>110/110</strong><span>{h(c['final_grade'])}</span></div><div><strong>9,2/10</strong><span>{h(c['module_average'])}</span></div></div>{modules}</article><div class="education-side"><article class="education-card"><span class="institution">{h(c['unict_name'])}</span><h3>{h(c['unict_degree'])}</h3><span class="status-pill">{h(c['ongoing'])}</span></article><article class="education-card"><span class="institution">I.T. Archimede</span><h3>{h(c['archimede_degree'])}</h3><a href="{path(lang,'projects')}#project-radar">{h(c['archimede_link'])} <span aria-hidden="true">↗</span></a></article></div></div></div></section>'''
    return shell(lang,'experience',body,f'{c["experience_label"]} & {c["education_label"]} | Samuel Okotako',c['experience_intro'])


def contact(lang):
    c = CONTENT[lang]
    reasons = ''.join(f'<option value="{value}">{h(c[key])}</option>' for value, key in (
        ('hiring', 'form_reason_hiring'),
        ('project', 'form_reason_project'),
        ('collaboration', 'form_reason_collaboration'),
        ('question', 'form_reason_question'),
        ('other', 'form_reason_other'),
    ))
    body = f'''<section class="section contact inner-page" id="contact" aria-labelledby="contact-title"><div class="container contact-layout"><div class="contact-copy"><p class="eyebrow">{h(c['contact_label'])}</p><h1 id="contact-title">{h(c['contact_title'])}</h1><p>{h(c['contact_intro'])}</p><div class="contact-actions"><a class="button button--solid" href="#contactForm">{h(c['contact_form_action'])}<span aria-hidden="true">↗</span></a><!--email_off--><a class="contact-email" href="mailto:{h(CONTACT_EMAIL)}">{h(CONTACT_EMAIL)}</a><!--/email_off--></div><div class="contact-social"><a href="https://github.com/samueldvi" target="_blank" rel="noopener noreferrer">GitHub ↗</a><a href="https://www.linkedin.com/in/okotako-samuel-44492620b" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a></div></div><div class="form-panel"><div class="form-panel__head"><h2>{h(c['form_title'])}</h2></div><p id="formNote">{h(c['form_note'])}</p>
<form id="contactForm" action="https://formspree.io/f/xgaappab" method="POST" aria-describedby="formNote formPrivacy" data-sending="{h(c['form_sending'])}" data-success="{h(c['form_success'])}" data-error-required="{h(c['form_error_required'])}" data-error-email="{h(c['form_error_email'])}" data-error-invalid="{h(c['form_error_invalid'])}" data-error-server-field="{h(c['form_error_server_field'])}" data-error-validation="{h(c['form_error_validation'])}" data-error-server-validation="{h(c['form_error_server_validation'])}" data-error-rate="{h(c['form_error_rate'])}" data-error-blocked="{h(c['form_error_blocked'])}" data-error-honeypot="{h(c['form_error_honeypot'])}" data-error-http="{h(c['form_error_http'])}" data-error-network="{h(c['form_error_network'])}">
<fieldset><legend class="visually-hidden">{h(c['form_title'])}</legend>
<div class="form-field"><label for="contactName">{h(c['form_name'])}</label><input id="contactName" name="name" type="text" autocomplete="name" required maxlength="120" aria-describedby="contactNameError"><span class="form-field-error" id="contactNameError" data-error-for="name"></span></div>
<div class="form-field"><label for="contactEmail">{h(c['form_email'])}</label><input id="contactEmail" name="email" type="email" autocomplete="email" inputmode="email" required maxlength="254" aria-describedby="contactEmailError"><span class="form-field-error" id="contactEmailError" data-error-for="email"></span></div>
<div class="form-field"><label for="contactReason">{h(c['form_reason'])}</label><select id="contactReason" name="reason" required aria-describedby="contactReasonError"><option value="">{h(c['form_reason_placeholder'])}</option>{reasons}</select><span class="form-field-error" id="contactReasonError" data-error-for="reason"></span></div>
<div class="form-field"><label for="contactMessage">{h(c['form_message'])}</label><textarea id="contactMessage" name="message" rows="5" required maxlength="10000" aria-describedby="contactMessageError"></textarea><span class="form-field-error" id="contactMessageError" data-error-for="message"></span></div>
</fieldset>
<div class="form-honeypot" aria-hidden="true"><label for="contactWebsite">Website</label><input id="contactWebsite" name="_gotcha" type="text" tabindex="-1" autocomplete="off"></div>
<p class="form-privacy" id="formPrivacy">{h(c['form_privacy'])} <a href="https://formspree.io/legal/privacy-policy/" target="_blank" rel="noopener noreferrer">{h(c['form_privacy_link'])}</a> {h(c['form_privacy_tail'])}</p>
<button type="submit">{h(c['form_button'])}</button><p class="form-status" data-form-status role="status" aria-live="polite" aria-atomic="true"></p>
</form></div></div></section>'''
    return shell(lang, 'contact', body, f'{c["contact_label"]} | Samuel Okotako', c['contact_intro'])



def project_detail(lang, item):
    labels=EXTRA[lang]; p=item['translations'][lang]; case=CASE_STUDIES[lang][item['id']]
    simple_fields=[('case_context','context'),('case_problem','problem'),('case_goal','goal'),('case_responsibility','responsibility')]
    sections=''.join(f'<section class="case-section"><h2>{h(labels[label])}</h2><p>{h(case[key])}</p></section>' for label,key in simple_fields)
    sections+=f'<section class="case-section case-section--architecture" id="architecture"><h2>{h(labels["case_architecture"])}</h2><div>{process_diagram(item, lang)}</div></section>'
    sections+=f'<section class="case-section"><h2>{h(labels["case_implementation"])}</h2><p>{h(case["architecture"])}</p></section>'
    if PROJECT_VISUALS[item['id']]['kind'] == 'screenshot':
        sections+=f'<div class="case-visual-break">{project_image(item, lang)}</div>'
    decisions=''.join(f'<li><h3>{h(part["heading"])}</h3><p>{h(part["text"])}</p></li>' for part in case['decisions'])
    sections+=f'<section class="case-section"><h2>{h(labels["case_decisions"])}</h2><ul class="case-list">{decisions}</ul></section>'
    sections+=f'<section class="case-section"><h2>{h(labels["case_checks"])}</h2><p>{h(case["checks"])}</p></section>'
    results=''.join(f'<li><strong>{h(part["label"])}</strong><p>{h(part["detail"])}</p></li>' for part in case['results'])
    sections+=f'<section class="case-section"><h2>{h(case.get("results_heading", labels["case_results"]))}</h2><ul class="case-list">{results}</ul></section>'
    sections+=f'<section class="case-section"><h2>{h(labels["case_limits"])}</h2><p>{h(case["limits"])}</p></section>'
    stack=''.join(f'<li>{h(technology)}</li>' for technology in case['technologies'])
    sections+=f'<section class="case-section"><h2>{h(labels["case_technologies"])}</h2><ul class="case-stack">{stack}</ul></section>'
    repository=f'<p class="case-repository"><a href="{h(item["github"])}" target="_blank" rel="noopener noreferrer">{h(labels["case_repository"])} ↗</a></p>' if item.get('github') else ''
    index = PROJECT_DETAILS.index(item)
    next_item = PROJECT_DETAILS[(index + 1) % len(PROJECT_DETAILS)]
    next_link = f'<a class="case-next" href="{path(lang,"projects",next_item["id"])}"><span>{h(labels["case_next"])}</span><strong>{h(next_item["translations"][lang]["name"])}</strong><span aria-hidden="true">↗</span></a>' if len(PROJECT_DETAILS) > 1 else ''
    body = f'<article class="inner-page case-page"><div class="case-hero section"><div class="container"><a class="case-hero__back" href="{path(lang,"projects")}#project-{h(item["id"])}">← {h(labels["case_back"])}</a><p class="eyebrow"><span class="eyebrow-rule"></span>{h(p["type"])}</p><h1>{h(p["name"])}</h1><p class="page-lead">{h(p["teaser"])}</p><div class="case-hero__actions"><a class="case-jump" href="#architecture">{h(labels["case_jump"])} <span aria-hidden="true">↓</span></a></div></div></div><div class="container case-body"><div class="case-content">{sections}{repository}</div><nav class="case-footer" aria-label="{h(labels["case_back"])}"><a class="case-back" href="{path(lang,"projects")}#project-{h(item["id"])}">← {h(labels["case_back"])}</a>{next_link}</nav></div></article>'
    return shell(lang,'projects',body,f'{p["name"]} | Samuel Okotako',p['teaser'],slug_value=item['id'])


def article_body(item, lang):
    location = ROOT / 'content' / 'articles' / slug(item['slug']) / f'{lang}.html'
    if not location.is_file():
        raise ValueError(f'Missing article body: {location.relative_to(ROOT)}')
    markup = location.read_text(encoding='utf-8')
    class ArticleParser(HTMLParser):
        allowed = {'p','h2','h3','h4','ul','ol','li','strong','em','code','pre','blockquote','a','br'}
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts = []
            self.stack = []
        def handle_starttag(self, tag, attrs):
            if tag not in self.allowed:
                raise ValueError(f'Unsupported article HTML tag: {tag}')
            if tag == 'a':
                if len(attrs) != 1 or attrs[0][0] != 'href':
                    raise ValueError('Article links need only an href attribute')
                href = attrs[0][1] or ''
                if not safe_article_href(href):
                    raise ValueError('Article link must be HTTPS, local or mailto')
                self.parts.append(f'<a href="{h(href)}" rel="noopener noreferrer">')
            elif attrs:
                raise ValueError(f'Article {tag} cannot carry attributes')
            else:
                self.parts.append(f'<{tag}>')
            if tag != 'br': self.stack.append(tag)
        def handle_startendtag(self, tag, attrs):
            if tag != 'br' or attrs:
                raise ValueError('Only a plain br may be self-closing')
            self.parts.append('<br>')
        def handle_endtag(self, tag):
            if not self.stack or self.stack.pop() != tag:
                raise ValueError('Unbalanced article HTML')
            self.parts.append(f'</{tag}>')
        def handle_data(self, data): self.parts.append(h(data))
        def handle_entityref(self, name): self.parts.append(h(f'&{name};'))
        def handle_charref(self, name): self.parts.append(h(f'&#{name};'))
        def handle_comment(self, data): raise ValueError('Article comments are not supported')
        def handle_decl(self, decl): raise ValueError('Article declarations are not supported')
    parser = ArticleParser()
    try:
        parser.feed(markup)
        parser.close()
        if parser.stack: raise ValueError('Unbalanced article HTML')
    except ValueError as error:
        raise ValueError(f'Unsafe article content in {location.relative_to(ROOT)}: {error}') from error
    return ''.join(parser.parts)


def writing(lang):
    c=EXTRA[lang]
    localized=[item for item in ARTICLES if lang in item['languages']]
    links=''.join(f'<article class="listing-card" data-article-card data-search="{h(" ".join((item["translations"][lang]["title"], item["translations"][lang]["description"], *item["categories"], *item.get("tags", []))))}"><time datetime="{h(article_date(item, lang))}">{h(article_date(item, lang))}</time><h2><a href="{path(lang,"writing",item["slug"])}">{h(item["translations"][lang]["title"])}</a></h2><p>{h(item["translations"][lang]["description"])}</p><span>{h(", ".join(item["categories"]))}</span></article>' for item in localized)
    search=f'<label class="writing-search">{h(c["writing_search"])}<input type="search" id="writingSearch" maxlength="120" autocomplete="off" aria-controls="writingResults"></label><p class="visually-hidden" id="writingSearchStatus" role="status" aria-live="polite"></p>' if localized else ''
    listing=f'<div class="listing-grid" id="writingResults">{links}</div>' if localized else f'<p class="page-lead">{h(c["writing_empty"])}</p>'
    body=f'<section class="section inner-page listing-page"><div class="container"><p class="eyebrow">{h(c["writing_nav"])}</p><h1>{h(c["writing_title"])}</h1><p class="page-lead">{h(c["writing_intro"])}</p>{search}{listing}</div></section>'
    if localized:
        body+=f'<script src="/writing-search.js" defer data-no-results="{h(c["writing_no_results"])}" data-results="{h(c["writing_results"])}"></script>'
    return shell(lang,'writing',body,f'{c["writing_title"]} | Samuel Okotako',c['writing_intro'],seo_noindex=not localized)


def article_page(lang, item):
    c=EXTRA[lang]; p=item['translations'][lang]
    markup=article_body(item,lang)
    words=len(re.findall(r'\b\w+\b',re.sub(r'<[^>]+>',' ',markup)))
    reading=max(1,(words+199)//200)
    labels=' · '.join([*item['categories'],*item.get('tags',[])])
    share=''
    if ORIGIN:
        url=absolute(path(lang,'writing',item['slug']))
        share=f'<div class="article-share"><span>{h(c["writing_share"])}</span><a href="https://www.linkedin.com/sharing/share-offsite/?url={quote(url,safe="")}" target="_blank" rel="noopener noreferrer">LinkedIn</a><a href="mailto:?subject={quote(p["title"])}&amp;body={quote(url,safe="")}">{h(c["writing_share_email"])}</a></div>'
    related=[other for other in ARTICLES if other['slug']!=item['slug'] and lang in other['languages'] and set(other['categories']) & set(item['categories'])][:3]
    related_links=''.join(f'<li><a href="{path(lang,"writing",other["slug"])}">{h(other["translations"][lang]["title"])}</a></li>' for other in related)
    related_html=f'<aside class="article-related"><h2>{h(c["writing_related"])}</h2><ul>{related_links}</ul></aside>' if related else ''
    body=f'<article class="section inner-page article-page"><div class="container"><p class="eyebrow">{h(labels)}</p><h1>{h(p["title"])}</h1><p class="page-lead">{h(p["description"])}</p><p class="article-date"><time datetime="{h(article_date(item, lang))}">{h(c["published"])} {h(article_date(item, lang))}</time> · {reading} {h(c["writing_read_minutes"])}</p><div class="article-body">{markup}</div>{share}{related_html}</div></article>'
    image=item['image']['src'] if item['image'] else None
    if item['image']:
        media=item['image']
        srcset=f' srcset="{h(media["srcset"])}" sizes="(max-width: 820px) 100vw, 820px"' if media.get('srcset') else ''
        visual=f'<figure class="article-image"><img src="{h(media["src"])}"{srcset} width="{int(media["width"])}" height="{int(media["height"])}" alt="{h(media["alt"][lang])}" decoding="async"></figure>'
        body=body.replace('<div class="article-body">',visual+'<div class="article-body">')
    return shell(lang,'writing',body,p.get('seo_title') or f'{p["title"]} | Samuel Okotako',p.get('seo_description') or p['description'],slug_value=item['slug'],image=image,article=item)


def gallery(lang):
    c=EXTRA[lang]
    cards=[]
    for item in GALLERIES:
        p=item['translations'][lang]; media=item['media']
        if item['kind']=='image':
            srcset=''
            if media.get('srcset'):
                srcset=f' srcset="{h(media["srcset"])}" sizes="(max-width: 700px) 100vw, 50vw"'
            visual=f'<img src="{h(media["src"])}"{srcset} width="{int(media["width"])}" height="{int(media["height"])}" alt="{h(p["alt"])}" loading="lazy" decoding="async">'
        elif item['kind']=='video':
            visual=f'<video controls preload="none" poster="{h(media["poster"])}" width="{int(media["width"])}" height="{int(media["height"])}" aria-label="{h(p["alt"])}"><source src="{h(media["src"])}"></video>'
        else:
            visual=f'<div class="embed-shell"><img src="{h(media["poster"])}" width="{int(media["width"])}" height="{int(media["height"])}" alt="" loading="lazy"><button type="button" data-embed-url="{h(media["url"])}" data-embed-title="{h(p["alt"])}" data-embed-width="{int(media["width"])}" data-embed-height="{int(media["height"])}">▶ {h(p["title"])}</button><noscript><a href="{h(media["url"])}">{h(p["title"])}</a></noscript></div>'
        cards.append(f'<figure class="gallery-card">{visual}<figcaption><h2>{h(p["title"])}</h2><p>{h(p["description"])}</p><small>© {h(item["author"])}</small></figcaption></figure>')
    body=f'<section class="section inner-page gallery-page"><div class="container"><p class="eyebrow">{h(c["gallery_nav"])}</p><h1>{h(c["gallery_title"])}</h1><p class="page-lead">{h(c["gallery_intro"])}</p><div class="gallery-grid">{"".join(cards)}</div></div></section>'
    return shell(lang,'gallery',body,f'{c["gallery_title"]} | Samuel Okotako',c['gallery_intro'])



def moments(lang):
    c=EXTRA[lang]
    cards=[]
    for item in MOMENTS:
        p=item['translations'][lang]; media=item['media']
        small=h(media['small']); medium=h(media['medium']); large=h(media['large'])
        srcset = f' srcset="{small} {int(media["small_width"])}w, {medium} {int(media["medium_width"])}w" sizes="(max-width: 700px) 100vw, 50vw"' if media['small_width'] < media['medium_width'] else ''
        cards.append(f'<figure class="moment-card" id="moment-{h(item["slug"])}"><a class="moment-open" href="{large}" data-moment-open data-title="{h(p["title"])}" data-caption="{h(p["caption"])}" data-alt="{h(p["alt"])}" aria-label="{h(c["moments_open"])}: {h(p["title"])}"><img src="{medium}"{srcset} width="{int(media["width"])}" height="{int(media["height"])}" alt="{h(p["alt"])}" loading="lazy" decoding="async"></a><figcaption><span class="eyebrow">{h(c["moment_categories"][item["category"]])}</span><h2>{h(p["title"])}</h2><p>{h(p["caption"])}</p><small>© {h(item["rights"]["credit"])}</small></figcaption></figure>')
    lightbox=f'<dialog class="moment-lightbox" id="momentLightbox" aria-labelledby="momentLightboxTitle"><div class="moment-lightbox__top"><h2 id="momentLightboxTitle"></h2><button id="momentLightboxClose" type="button" aria-label="{h(c["moments_close"])}">×</button></div><figure><img id="momentLightboxImage" alt=""><figcaption id="momentLightboxCaption"></figcaption></figure></dialog>'
    body=f'<section class="section inner-page moments-page"><div class="container"><p class="eyebrow">{h(c["moments_nav"])}</p><h1>{h(c["moments_title"])}</h1><p class="page-lead">{h(c["moments_intro"])}</p><div class="moments-grid">{"".join(cards)}</div></div></section>{lightbox}'
    return shell(lang,'moments',body,f'{c["moments_title"]} | Samuel Okotako',c['moments_intro'])


def initiatives(lang):
    c=EXTRA[lang]
    cards=''.join(f'<article class="listing-card"><span class="project-category">{h(item["category"])}</span><h2>{h(item["translations"][lang]["title"])}</h2><p>{h(item["translations"][lang]["summary"])}</p></article>' for item in INITIATIVES)
    body=f'<section class="section inner-page listing-page"><div class="container"><p class="eyebrow">{h(c["initiatives_nav"])}</p><h1>{h(c["initiatives_title"])}</h1><p class="page-lead">{h(c["initiatives_intro"])}</p><div class="listing-grid">{cards}</div></div></section>'
    return shell(lang,'initiatives',body,f'{c["initiatives_title"]} | Samuel Okotako',c['initiatives_intro'])

def not_found(lang, *, root=False):
    c={**CONTENT[lang],**EXTRA[lang]}
    home_href=path(lang)
    projects_href=path(lang,'projects')
    language_links=''
    if root:
        links=''.join(f'<a href="{path(code)}" hreflang="{code}" lang="{code}">{label} ↗</a>' for code,label in [('it','Italiano'),('en','English'),('fr','Français')])
        language_links=f'<nav class="not-found-languages" aria-label="{h(c["language_label"])}">{links}</nav>'
    body=f'<section class="section not-found"><span class="not-found__numeral" aria-hidden="true">404</span><div class="container"><p class="eyebrow">404 / {h(c["not_found_title"])}</p><h1>{h(c["not_found_title"])}</h1><p>{h(c["not_found_text"])}</p><div class="hero-actions"><a class="button button--solid" href="{home_href}">{h(c["not_found_home"])} <span aria-hidden="true">↗</span></a><a class="button button--outline" href="{projects_href}">{h(c["not_found_projects"])}</a></div>{language_links}</div></section>'
    return shell(lang,'404',body,f'404 | Samuel Okotako',c['not_found_text'],not_found=True,root=root)


def root_landing():
    c=EXTRA['en']; ui=CONTENT['en']
    seo=seo_head(None,'home',c['gateway_title'],c['gateway_description'])
    cards=''.join(f'<a class="language-card" href="{code}/" data-language="{code}" hreflang="{code}" lang="{code}"><span>{code.upper()}</span><strong>{h(name)}</strong><small>{h(c[f"gateway_card_{code}"])}</small><span aria-hidden="true">↗</span></a>' for code,name in [('it','Italiano'),('en','English'),('fr','Français')])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{h(c["gateway_title"])}</title>{seo}{early_theme()}<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="style.css"><script src="script.js" defer></script></head><body data-page="gateway"><a class="skip-link" href="#main">{h(ui["skip"])}</a><header class="site-header"><div class="container header-inner"><a class="wordmark" href="/" aria-label="SO Samuel Okotako — {h(ui["nav"][0])}"><span class="wordmark-mark" aria-hidden="true">S<span>O</span></span><span>Samuel <strong>Okotako</strong></span></a><div class="header-tools">{theme_control(ui)}</div></div></header><main id="main" class="gateway-main"><div class="container"><p class="eyebrow"><span class="eyebrow-rule"></span>{h(c["gateway_eyebrow"])}</p><h1>{h(c["gateway_heading"])}</h1><p>{h(c["gateway_intro"])}</p><p class="gateway-hint" id="languageHint" aria-live="polite" data-legacy-hint="{h(c["gateway_legacy"])}" data-suggested-template="{h(c["gateway_suggested"])}">{h(c["gateway_initial"])}</p><div class="language-grid">{cards}</div></div></main><footer class="site-footer"><div class="container footer-inner"><span>© <span data-current-year>{datetime.now(timezone.utc).year}</span> Samuel Okotako</span><a href="en/">{h(c["gateway_enter"])} ↗</a></div></footer></body></html>'''


def root_404():
    return not_found('en', root=True)


def published_media_sources():
    sources = list(SITE_ASSETS)
    for item in PROJECTS:
        visual = PROJECT_VISUALS[item['id']]
        if visual['kind'] == 'screenshot':
            media = visual['media']
            sources.extend((media['src'], media['license_file']))
            sources.extend(media_sources_from_srcset(media['webp_srcset']))
    for media in [HOME_MEDIA['portrait'], HOME_MEDIA['creative'], *HOME_MEDIA['projects'].values()]:
        if media is None:
            continue
        sources.append(media['src'])
        for key in ('avif_srcset', 'webp_srcset', 'srcset'):
            sources.extend(media_sources_from_srcset(media.get(key, '')))
    for item in ARTICLES:
        if item['image']:
            sources.append(item['image']['src'])
            for candidate in item['image'].get('srcset', '').split(','):
                if candidate.strip():
                    sources.append(candidate.strip().split()[0])
    for item in MOMENTS:
        sources.extend(item['media'][key] for key in ('small', 'medium', 'large'))
    for item in GALLERIES:
        media = item['media']
        if media.get('src'):
            sources.append(media['src'])
        if media.get('poster'):
            sources.append(media['poster'])
        for candidate in media.get('srcset', '').split(','):
            if candidate.strip():
                sources.append(candidate.strip().split()[0])
    return sorted(set(sources))


def media_file(source):
    if not source.startswith('/assets/'):
        raise ValueError(f'Published media must use /assets/: {source}')
    relative = Path(source.lstrip('/'))
    original = (ROOT / relative).resolve()
    asset_root = (ROOT / 'assets').resolve()
    if asset_root not in original.parents or not original.is_file():
        raise ValueError(f'Missing or invalid published asset: {source}')
    return original, relative


def copy_published_media():
    """Copy only media referenced by published entries into the deploy output."""
    for source in published_media_sources():
        original, relative = media_file(source)
        destination = OUTPUT / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, destination)
    for item in DOCUMENTS:
        original, _ = media_file(item.get('source', item['file']))
        destination = OUTPUT / item['file'].lstrip('/')
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, destination)

def save(local_path, markup):
    target=OUTPUT/local_path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(markup,encoding='utf-8')


def write_security_headers():
    """Cloudflare Pages static response headers with an enforced CSP."""
    inline_scripts = set()
    for file in OUTPUT.rglob('*.html'):
        markup = file.read_text(encoding='utf-8')
        if re.search(r'\sstyle=', markup, flags=re.I):
            raise ValueError(f'Inline style needs CSP review: {file.relative_to(OUTPUT)}')
        for body in re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', markup, flags=re.S | re.I):
            if not body.strip():
                continue
            digest = base64.b64encode(hashlib.sha256(body.encode('utf-8')).digest()).decode('ascii')
            inline_scripts.add(f"'sha256-{digest}'")
    frame_hosts = sorted({f'{urlsplit(item["media"]["url"]).scheme}://{urlsplit(item["media"]["url"]).netloc}'
                          for item in GALLERIES if item['kind'] == 'embed'})
    analytics_script_host = ' https://www.googletagmanager.com' if ANALYTICS_ENABLED else ''
    analytics_collect_hosts = ' https://www.google-analytics.com https://region1.google-analytics.com' if ANALYTICS_ENABLED else ''
    directives = ["default-src 'self'", "base-uri 'none'", "object-src 'none'",
                  "script-src 'self'" + analytics_script_host + ' ' + ' '.join(sorted(inline_scripts)),
                  "style-src 'self'", "img-src 'self' data:" + analytics_collect_hosts, "font-src 'self'",
                  "connect-src 'self' https://formspree.io" + analytics_collect_hosts, "media-src 'self'",
                  "frame-src " + (' '.join(frame_hosts) if frame_hosts else "'none'"),
                  "form-action 'self' https://formspree.io", "frame-ancestors 'none'"]
    csp = '; '.join(directives)
    if len('  Content-Security-Policy: ' + csp) > 2000:
        raise ValueError('CSP header exceeds the Cloudflare Pages line limit')
    lines = ['/*', '  X-Content-Type-Options: nosniff',
             '  Referrer-Policy: strict-origin-when-cross-origin',
             '  Permissions-Policy: camera=(), microphone=(), geolocation=()',
             '  X-Frame-Options: DENY',
             '  Strict-Transport-Security: max-age=31536000',
             f'  Content-Security-Policy: {csp}']
    if not INDEXING_ENABLED:
        lines.append('  X-Robots-Tag: noindex')
    save(Path('_headers'), '\n'.join(lines) + '\n')


def sitemap_paths():
    paths=['/']
    for lang in LANGS:
        paths += [path(lang,route) for route in routes()
                  if route != 'writing' or any(lang in item['languages'] for item in ARTICLES)]
        paths += [path(lang,'writing',item['slug']) for item in ARTICLES if lang in item['languages']]
        paths += [path(lang,'projects',item['id']) for item in PROJECT_DETAILS]
    paths += [item['file'] for item in DOCUMENTS]
    return paths


def writing_feed(lang):
    items=[]
    for item in sorted((item for item in ARTICLES if lang in item['languages']), key=lambda row: article_date(row, lang), reverse=True):
        content=item['translations'][lang]
        url=absolute(path(lang,'writing',item['slug']))
        published=format_datetime(datetime.fromisoformat(article_date(item,lang)).replace(tzinfo=timezone.utc))
        items.append(f'<item><title>{h(content["title"])}</title><link>{h(url)}</link><guid isPermaLink="true">{h(url)}</guid><description>{h(content["description"])}</description><pubDate>{published}</pubDate></item>')
    archive=absolute(path(lang,'writing'))
    return f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Samuel Okotako — Writing ({lang.upper()})</title><link>{h(archive)}</link><description>{h(EXTRA[lang]["writing_intro"])}</description><language>{lang}</language>{"".join(items)}</channel></rss>'



def read_redirects():
    """Allow only reviewed, exact permanent migrations; never catch missing pages."""
    source = ROOT / '_redirects'
    if not source.exists():
        return None
    published_paths = set(sitemap_paths()) | set(published_media_sources())
    rules = []
    for raw in source.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) != 3 or parts[2] != '301':
            raise ValueError(f'Invalid _redirects rule: {raw}')
        old, new, _ = parts
        if not old.startswith('/') or not new.startswith('/') or '*' in old+new or ':' in old+new:
            raise ValueError(f'Only exact local paths are allowed in _redirects: {raw}')
        if old == new:
            raise ValueError(f'Redirect to self: {raw}')
        if old in published_paths:
            raise ValueError(f'Redirect source is still a published route: {raw}')
        if new.split('#',1)[0] not in published_paths:
            raise ValueError(f'Redirect destination is not a published route: {raw}')
        rules.append((old,new))
    if not rules:
        raise ValueError('_redirects exists but contains no migrations')
    graph = {old:new.split('#',1)[0] for old,new in rules}
    if len(graph) != len(rules):
        raise ValueError('Duplicate _redirects source')
    for start in graph:
        seen = set()
        node = start
        while node in graph:
            if node in seen:
                raise ValueError(f'Redirect loop at {node}')
            seen.add(node)
            node = graph[node]
    return source

def main():
    validate()
    redirects = read_redirects()
    if OUTPUT.exists():
        if not (OUTPUT / '.generated-by-build-pages').exists():
            raise RuntimeError('Refusing to replace public/ without generator marker')
        shutil.rmtree(OUTPUT)  # Generated assets only; source lives outside public/.
    OUTPUT.mkdir()
    (OUTPUT / '.generated-by-build-pages').write_text('Generated by build_pages.py; edit sources outside public/.\n')
    shutil.copy2(ROOT / 'style.css', OUTPUT / 'style.css')
    shutil.copy2(ROOT / 'script.js', OUTPUT / 'script.js')
    shutil.copy2(ROOT / 'site-search.js', OUTPUT / 'site-search.js')
    shutil.copy2(ROOT / 'quick-actions.js', OUTPUT / 'quick-actions.js')
    shutil.copy2(ROOT / 'contact-form.js', OUTPUT / 'contact-form.js')
    shutil.copy2(ROOT / 'writing-search.js', OUTPUT / 'writing-search.js')
    if ANALYTICS_ENABLED:
        shutil.copy2(ROOT / 'analytics-consent.js', OUTPUT / 'analytics-consent.js')
    if redirects:
        shutil.copy2(redirects, OUTPUT / '_redirects')
    builders={'home':home,'about':about,'projects':projects,'experience':experience,'contact':contact,'writing':writing,'gallery':gallery,'moments':moments,'initiatives':initiatives}
    for lang in LANGS:
        save(Path('search-index') / f'{lang}.json', json.dumps(search_index(lang), ensure_ascii=False, separators=(',', ':')))
        for route in routes():
            local=Path(lang)/('index.html' if route=='home' else f'{route}/index.html')
            save(local,builders[route](lang))
        save(Path(lang)/'404.html',not_found(lang))
        for item in ARTICLES:
            if lang in item['languages']:
                save(Path(lang)/'writing'/item['slug']/'index.html',article_page(lang,item))
        for item in PROJECT_DETAILS:
            save(Path(lang)/'projects'/item['id']/'index.html',project_detail(lang,item))
    copy_published_media()
    save(Path('index.html'),root_landing())
    save(Path('404.html'),root_404())
    if ORIGIN:
        for lang in LANGS:
            if any(lang in item['languages'] for item in ARTICLES):
                save(Path(lang)/'writing'/'feed.xml', writing_feed(lang))
        urls=''.join(f'<url><loc>{h(absolute(item))}</loc></url>' for item in sitemap_paths())
        save(Path('sitemap.xml'),f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
        save(Path('robots.txt'),f'User-agent: *\nAllow: /\nSitemap: {absolute("/sitemap.xml")}\n')
    else:
        # Crawlers must be able to read the page-level noindex directive.
        save(Path('robots.txt'),'User-agent: *\nAllow: /\n')
    write_security_headers()
    print(f'Generated {len(routes())*3+5+len(ARTICLES)*3+len(PROJECT_DETAILS)*3} HTML files; {len(PROJECTS)} projects; {len(ARTICLES)} articles; {len(GALLERIES)} gallery items; {len(MOMENTS)} moments; {len(INITIATIVES)} initiatives.')
    if not INDEXING_ENABLED:
        print('Indexing disabled: noindex; canonical, hreflang and sitemap deferred.')
    else:
        print(f'Indexing enabled for {ORIGIN}.')


if __name__=='__main__':
    main()
