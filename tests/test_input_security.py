"""Trust-boundary checks for content rendered into static pages."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_pages


class EmbedUrlTests(unittest.TestCase):
    def test_only_reviewed_https_players(self):
        for value in (
            'https://www.youtube-nocookie.com/embed/0123456789A',
            'https://player.vimeo.com/video/123456',
        ):
            self.assertTrue(build_pages.safe_embed_url(value), value)

        for value in (
            '', 'javascript:alert(1)', 'http://player.vimeo.com/video/123',
            'https://evil.example/embed/0123456789A',
            'https://player.vimeo.com.evil.example/video/123',
            'https://user:pass@player.vimeo.com/video/123',
            'https://player.vimeo.com:8443/video/123',
            'https://player.vimeo.com/video/123?autoplay=1',
            'https://player.vimeo.com/video/123#fragment',
            'https://[broken/video/123',
        ):
            self.assertFalse(build_pages.safe_embed_url(value), value)


class ArticleBodyTests(unittest.TestCase):
    def render(self, markup):
        with tempfile.TemporaryDirectory() as directory:
            article = Path(directory) / 'content/articles/sample/en.html'
            article.parent.mkdir(parents=True)
            article.write_text(markup, encoding='utf-8')
            with patch.object(build_pages, 'ROOT', Path(directory)):
                return build_pages.article_body({'slug': 'sample'}, 'en')

    def test_text_and_entities_are_escaped(self):
        self.assertEqual(self.render('<p>Data &amp; governance</p>'), '<p>Data &amp; governance</p>')
        self.assertEqual(self.render('<p>東京 &amp; données</p>'), '<p>東京 &amp; données</p>')

    def test_article_link_destinations(self):
        for value in ('/en/projects/', '/en/projects/#overview', 'https://github.com/samueldvi/bike-sharing-platform', 'mailto:hello@example.com'):
            self.assertTrue(build_pages.safe_article_href(value), value)
        for value in ('javascript:alert(1)', '//evil.example/', 'https://user:pass@evil.example/',
                      'https://evil.example:8080/', 'data:text/html,test', 'mailto:hello@example.com?body=secret',
                      '/en/\\evil', '/en/projects/\nX-Test: value', 'x' * 3000):
            self.assertFalse(build_pages.safe_article_href(value), value)

    def test_executable_markup_and_url_schemes_are_rejected(self):
        for markup in (
            '<script>alert(1)</script>',
            '<img src=x onerror=alert(1)>',
            '<p onclick="alert(1)">Content</p>',
            '<a href="javascript:alert(1)">Click</a>',
            '<a href="data:text/html,test">Click</a>',
            '<a href="//evil.example/">Click</a>',
        ):
            with self.subTest(markup=markup), self.assertRaises(ValueError):
                self.render(markup)


if __name__ == '__main__':
    unittest.main()
