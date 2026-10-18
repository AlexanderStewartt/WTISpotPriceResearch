"""Credential loading tests use synthetic values only and make no network calls."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.collectors import eia

class CredentialsTests(unittest.TestCase):
    def test_project_env_loads_even_with_utf8_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'.env').write_text('EIA_API_KEY="synthetic-file-value"\n',encoding='utf-8-sig')
            with patch.object(eia,'ROOT',root),patch.dict(os.environ,{},clear=True):
                self.assertEqual(eia.key(),'synthetic-file-value')

    def test_shell_value_takes_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'.env').write_text('EIA_API_KEY=synthetic-file-value\n',encoding='utf-8')
            with patch.object(eia,'ROOT',root),patch.dict(os.environ,{'EIA_API_KEY':'synthetic-shell-value'},clear=True):
                self.assertEqual(eia.key(),'synthetic-shell-value')

    def test_example_never_used_as_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'.env.example').write_text('EIA_API_KEY=synthetic-example-value\n',encoding='utf-8')
            with patch.object(eia,'ROOT',root),patch.dict(os.environ,{},clear=True):
                with self.assertRaisesRegex(RuntimeError,'unavailable'):
                    eia.key()

if __name__=='__main__': unittest.main(verbosity=2)
