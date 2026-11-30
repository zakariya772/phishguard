import unittest
from feature_extractor import _normalise_url, _validate_public_host, ScanError

class FeatureExtractorSafetyTests(unittest.TestCase):
    def test_adds_https_when_missing(self):
        self.assertEqual(_normalise_url('example.com'), 'https://example.com')
    def test_rejects_file_scheme(self):
        with self.assertRaises(ScanError):
            _normalise_url('file:///etc/passwd')
    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ScanError):
            _normalise_url('https://user:pass@example.com')
    def test_rejects_invalid_port(self):
        with self.assertRaises(ScanError):
            _normalise_url('https://example.com:99999')
    def test_rejects_loopback(self):
        with self.assertRaises(ScanError):
            _validate_public_host('127.0.0.1')
    def test_rejects_private_network(self):
        with self.assertRaises(ScanError):
            _validate_public_host('192.168.1.1')

if __name__ == '__main__':
    unittest.main()
