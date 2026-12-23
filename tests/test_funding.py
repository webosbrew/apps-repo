"""Checks for the sponsor links built from the `funding` package field. Run from the repository root:

    python3 -m unittest discover tests
"""
import unittest

from repogen import funding


class FundingTest(unittest.TestCase):

    def test_platform(self):
        self.assertEqual(funding.parse_links({'github': ['octocat']}), [
            {'href': 'https://github.com/sponsors/octocat', 'text': 'octocat on GitHub', 'icon': 'bi-github'},
        ])

    def test_custom_web_link(self):
        self.assertEqual(funding.parse_links({'custom': 'https://example.com/donate'}), [
            {'href': 'https://example.com/donate', 'text': 'example.com/donate', 'icon': 'bi-box-arrow-up-right'},
        ])

    def test_custom_crypto_addresses(self):
        bitcoin = 'bitcoin:1BoatSLRHtKNngkdXEeobR76b53LETtpyT'
        nano = 'nano:nano_1111111111111111111111111111111111111111111111111111hifc8npp'
        self.assertEqual(funding.parse_links({'custom': [bitcoin, nano]}), [
            {'href': bitcoin, 'text': 'Bitcoin', 'icon': 'bi-currency-bitcoin'},
            {'href': nano, 'text': 'Nano', 'icon': 'bi-coin'},
        ])

    def test_unknown_scheme(self):
        self.assertEqual(funding.parse_links({'custom': 'foo:bar'}), [
            {'href': 'foo:bar', 'text': 'Foo', 'icon': 'bi-wallet2'},
        ])

    def test_empty(self):
        self.assertIsNone(funding.parse_links({}))


if __name__ == '__main__':
    unittest.main()
