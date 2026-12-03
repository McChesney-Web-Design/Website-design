import base64
import hashlib
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts' / 'binary_asset_transfer.py'
if not SCRIPT.exists():
    SCRIPT = Path(__file__).with_name('binary_asset_transfer.py')
spec = importlib.util.spec_from_file_location('binary_asset_transfer', SCRIPT)
transfer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transfer)


class BinaryAssetTransferTests(unittest.TestCase):
    def test_exact_roundtrip(self):
        original = bytes(range(256)) * 257 + b'\x00\xff'
        encoded = transfer.encode(original)
        self.assertTrue(all(len(line) <= 128 for line in encoded.splitlines()))
        self.assertEqual(transfer.decode(encoded), original)
        self.assertEqual(transfer.verify(transfer.decode(encoded), transfer.fingerprint(original)), transfer.fingerprint(original))

    def test_known_git_object(self):
        self.assertEqual(transfer.fingerprint(b'hello\n')['git_blob_sha'], 'ce013625030ba8dba906f756967f9e9ca394464a')

    def test_corruption_and_truncation_fail(self):
        original = b'abcdef' * 100
        expected = transfer.fingerprint(original)
        for changed in (original[:-1], b'X' + original[1:], b'other'):
            with self.subTest(changed=changed[:8]):
                with self.assertRaises(ValueError):
                    transfer.verify(transfer.decode(transfer.encode(changed)), expected)
        with self.assertRaises(ValueError):
            transfer.decode('YWJj!')
        with self.assertRaises(ValueError):
            transfer.decode('YR==')

    def test_paged_text_whitespace(self):
        original = b'\x00\xff\x80' * 1000
        lines = transfer.encode(original).splitlines()
        pages = ['\r\n'.join(lines[i:i+7]) for i in range(0, len(lines), 7)]
        self.assertEqual(transfer.decode('\n'.join(pages)), original)


if __name__ == '__main__':
    unittest.main()
