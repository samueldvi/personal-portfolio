#!/usr/bin/env python3
"""Exercise local, preview and explicitly authorized production SEO modes.

All builds run in temporary copies; the real public/ tree is untouched.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://samuelokotako.com'
BRANCH = 'main'


def run_mode(name, settings, indexable):
    with TemporaryDirectory(prefix=f'portfolio-{name}-') as temp:
        site = Path(temp) / 'site'
        shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git', 'public', '__pycache__', '*.pyc', 'node_modules'))
        env = os.environ.copy()
        for key in ('SITE_URL', 'CF_PAGES', 'CF_PAGES_BRANCH', 'PORTFOLIO_PRODUCTION_BRANCH', 'PORTFOLIO_INDEXING', 'GA4_MEASUREMENT_ID'):
            env.pop(key, None)
        env.update(settings)
        for command in (('python3', '-B', 'build_pages.py'), ('python3', '-B', 'check_site.py')):
            result = subprocess.run(command, cwd=site, env=env, capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(f'{name} {command[-1]} failed:\n{result.stdout}\n{result.stderr}')
        home = (site / 'public/en/index.html').read_text(encoding='utf-8')
        writing = (site / 'public/en/writing/index.html').read_text(encoding='utf-8')
        robots = (site / 'public/robots.txt').read_text(encoding='utf-8')
        sitemap = site / 'public/sitemap.xml'
        feed = site / 'public/en/writing/feed.xml'
        has_en_articles = any(item.get('status') == 'published' and 'en' in item.get('languages', [])
                              for item in json.loads((site / 'content/articles.json').read_text(encoding='utf-8')))
        if indexable:
            assert f'<link rel="canonical" href="{ORIGIN}/en/">' in home
            assert f'<link rel="alternate" hreflang="x-default" href="{ORIGIN}/">' in home
            assert '<meta name="robots" content="noindex' not in home
            assert sitemap.is_file() and 'Allow: /' in robots
            assert feed.is_file() == has_en_articles
            assert ('type="application/rss+xml"' in writing) == has_en_articles
            if not has_en_articles:
                assert '<meta name="robots" content="noindex' in writing
                assert f'{ORIGIN}/en/writing/' not in sitemap.read_text(encoding='utf-8')
        else:
            assert '<meta name="robots" content="noindex' in home
            assert '<link rel="canonical"' not in home
            assert not sitemap.exists() and robots == 'User-agent: *\nAllow: /\n'
            assert not feed.exists() and 'type="application/rss+xml"' not in writing
        print(f'OK: {name} ({"indexable" if indexable else "noindex"})')


def main():
    run_mode('local', {'SITE_URL': ORIGIN}, False)
    run_mode('preview', {
        'SITE_URL': ORIGIN, 'CF_PAGES': '1', 'CF_PAGES_BRANCH': 'preview-branch',
    }, False)
    run_mode('former-production-branch', {
        'SITE_URL': ORIGIN, 'CF_PAGES': '1', 'CF_PAGES_BRANCH': 'feature/portfolio-v2',
    }, False)
    run_mode('public-simulation', {
        'SITE_URL': ORIGIN, 'CF_PAGES': '1', 'CF_PAGES_BRANCH': BRANCH,
    }, True)
    run_mode('main-with-stale-environment', {
        'SITE_URL': '', 'CF_PAGES': '1', 'CF_PAGES_BRANCH': BRANCH,
        'PORTFOLIO_PRODUCTION_BRANCH': 'feature/portfolio-v2', 'PORTFOLIO_INDEXING': 'disabled',
    }, True)
    run_mode('wrong-origin', {
        'SITE_URL': 'https://temporary.pages.dev', 'CF_PAGES': '1', 'CF_PAGES_BRANCH': BRANCH,
    }, False)
    run_analytics_fixture()
    run_cv_fixture()


def run_analytics_fixture():
    """A configured GA4 ID must never activate analytics on a preview build."""
    with TemporaryDirectory(prefix='portfolio-analytics-fixture-') as temp:
        site = Path(temp) / 'site'
        shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git', 'public', '__pycache__', '*.pyc', 'node_modules'))
        env = os.environ.copy()
        env.update({'SITE_URL': ORIGIN, 'CF_PAGES': '1', 'GA4_MEASUREMENT_ID': 'G-TEST123456'})
        env['CF_PAGES_BRANCH'] = 'feature/preview'
        result = subprocess.run(('python3', '-B', 'build_pages.py'), cwd=site, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert not (site / 'public/analytics-consent.js').exists()
        assert 'analyticsConsent' not in (site / 'public/en/index.html').read_text(encoding='utf-8')
        env['CF_PAGES_BRANCH'] = BRANCH
        result = subprocess.run(('python3', '-B', 'build_pages.py'), cwd=site, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert (site / 'public/analytics-consent.js').is_file()
        for lang in ('it', 'en', 'fr'):
            html = (site / f'public/{lang}/index.html').read_text(encoding='utf-8')
            assert 'analyticsConsent' in html and 'data-measurement-id="G-TEST123456"' in html
            assert 'https://www.googletagmanager.com/gtag/js' not in html
        headers = (site / 'public/_headers').read_text(encoding='utf-8')
        assert 'Content-Security-Policy:' in headers and 'https://www.googletagmanager.com' in headers
        print('OK: configured analytics is consent-gated and production-only (synthetic ID)')


def run_cv_fixture():
    """Only a complete approved IT/EN/FR set may appear in the localized HTML."""
    import hashlib
    with TemporaryDirectory(prefix='portfolio-cv-fixture-') as temp:
        site = Path(temp) / 'site'
        shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git', 'public', '__pycache__', '*.pyc', 'node_modules'))
        documents = []
        for lang in ('it', 'en', 'fr'):
            filename = f'Samuel_Okotako_Data_Engineer_{lang.upper()}.pdf'
            asset = site / 'assets/cv' / filename
            asset.parent.mkdir(parents=True, exist_ok=True)
            contents = b'%PDF-1.4\n% Temporary test fixture only\n%%EOF\n'
            asset.write_bytes(contents)
            documents.append({
                'status': 'published', 'slug': f'cv-{lang}', 'kind': 'cv', 'language': lang,
                'file': f'/cv/{filename}', 'source': f'/assets/cv/{filename}',
                'sha256': hashlib.sha256(contents).hexdigest(), 'updated': '2026-11-04',
                'approval': {'owner': True, 'privacy_reviewed': True},
                'translations': {code: {'title': f'CV {lang.upper()}', 'description': 'Temporary test fixture'} for code in ('it', 'en', 'fr')},
            })
        register = site / 'content/documents.json'
        register.write_text(json.dumps(documents), encoding='utf-8')
        env = os.environ.copy()
        for key in ('SITE_URL', 'CF_PAGES', 'CF_PAGES_BRANCH', 'PORTFOLIO_PRODUCTION_BRANCH', 'PORTFOLIO_INDEXING', 'GA4_MEASUREMENT_ID'):
            env.pop(key, None)
        for command in (('python3', '-B', 'build_pages.py'), ('python3', '-B', 'check_site.py')):
            result = subprocess.run(command, cwd=site, env=env, capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(f'CV fixture failed:\n{result.stdout}\n{result.stderr}')
        for lang in ('it', 'en', 'fr'):
            filename = f'Samuel_Okotako_Data_Engineer_{lang.upper()}.pdf'
            home = (site / f'public/{lang}/index.html').read_text(encoding='utf-8')
            label = {'it': 'Scarica il CV', 'en': 'Download resume', 'fr': 'Télécharger mon CV'}[lang]
            assert f'href="/cv/{filename}" type="application/pdf" download>{label}' in home
            assert (site / 'public/cv' / filename).is_file()
        assert not (site / 'public/assets/cv').exists()
        fr_asset = site / 'assets/cv/Samuel_Okotako_Data_Engineer_FR.pdf'
        fr_asset.write_bytes(fr_asset.read_bytes() + b' changed')
        changed = subprocess.run(('python3', '-B', 'build_pages.py'), cwd=site, env=env, capture_output=True, text=True)
        assert changed.returncode != 0 and 'differs from its approved PDF checksum' in changed.stderr, 'Changed CV passed checksum gate'
        fr_asset.write_bytes(contents)
        documents[2]['status'] = 'draft'
        register.write_text(json.dumps(documents), encoding='utf-8')
        result = subprocess.run(('python3', '-B', 'build_pages.py'), cwd=site, env=env, capture_output=True, text=True)
        assert result.returncode != 0 and 'Public CV requires one approved IT, EN and FR PDF' in result.stderr, 'Partial CV set was accepted'
        for item in documents:
            item['status'] = 'draft'
        (site / '_redirects').unlink(missing_ok=True)  # No migrated destination exists in the no-CV fixture.
        register.write_text(json.dumps(documents), encoding='utf-8')
        result = subprocess.run(('python3', '-B', 'build_pages.py'), cwd=site, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        for lang in ('it', 'en', 'fr'):
            assert 'home-contact__cv' not in (site / f'public/{lang}/index.html').read_text(encoding='utf-8')
        print('OK: localized CV download requires all three approved PDFs (temporary fixture)')

if __name__ == '__main__':
    main()
