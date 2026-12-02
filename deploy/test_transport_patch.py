import unittest
import importlib.util

spec = importlib.util.spec_from_file_location('patch', 'deploy/configure-transport.py')
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)


class TransportPatchTests(unittest.TestCase):
    def test_removes_initial_and_retry_websocket_transports(self):
        source = '/* upstream license */ var a={' + patch.FIRST + '};x.io.opts.' + patch.FALLBACK
        result = patch.rewrite(source)
        self.assertIn('/* upstream license */', result)
        self.assertNotIn('websocket', result)
        self.assertEqual(patch.rewrite(result), result)

    def test_rejects_changed_upstream_layout(self):
        for source in ['', patch.FIRST, patch.FALLBACK, patch.FIRST + patch.FIRST + patch.FALLBACK]:
            with self.assertRaises(ValueError):
                patch.rewrite(source)


if __name__ == '__main__':
    unittest.main()
