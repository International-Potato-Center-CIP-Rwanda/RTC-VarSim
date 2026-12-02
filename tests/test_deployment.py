"""Synthetic deployment checks: no research catalogue or raster is embedded."""
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import zipfile
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'platform_app.settings')
import django
django.setup()
from django.test import override_settings
from platform_app.runtime_paths import data_root, runs_root, job_folder
from platform_app.reference_catalogue import load_catalogue
from scripts.install_runtime_bundle import destination, install
from scripts.check_runtime import inspect


class DeploymentTests(unittest.TestCase):
    """Exercise fail-closed configuration and portable private data installation."""

    def production(self, **values):
        """Load production settings in an isolated synthetic environment."""
        env = {'DJANGO_SECRET_KEY':'synthetic-test-only-' + 'abcdefghij' * 8,
               'DJANGO_ALLOWED_HOSTS':'rtc.example.org'}
        env.update(values)
        with patch.dict(os.environ, env, clear=True):
            return runpy.run_module('platform_app.settings_production')

    def test_production_requires_real_configuration(self):
        """Reject an empty secret, wildcard hosts and enabled production debug."""
        for values in [{'DJANGO_SECRET_KEY':''}, {'DJANGO_ALLOWED_HOSTS':'*'},
                       {'DJANGO_DEBUG':'1'}, {'DJANGO_CSRF_TRUSTED_ORIGINS':'http://rtc.example.org'}]:
            with self.assertRaises(Exception):
                self.production(**values)
        settings = self.production()
        self.assertFalse(settings['DEBUG'])
        self.assertTrue(settings['CSRF_COOKIE_SECURE'])
        self.assertTrue(settings['SECURE_SSL_REDIRECT'])

    def test_proxy_trust_is_explicit(self):
        """Do not accept a client-provided HTTPS header unless the operator opts in."""
        self.assertNotIn('SECURE_PROXY_SSL_HEADER', self.production())
        self.assertEqual(self.production(RTCVARSIM_TRUST_PROXY='1')['SECURE_PROXY_SSL_HEADER'],
                         ('HTTP_X_FORWARDED_PROTO','https'))

    def test_local_defaults_and_external_paths(self):
        """Retain default paths and support external input/output directories."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            with override_settings(BASE_DIR=base):
                self.assertEqual(data_root(), base/'data')
                self.assertEqual(runs_root(), base/'runs')
            with override_settings(RTCVARSIM_DATA_DIR=base/'inputs', RTCVARSIM_RUNS_DIR=base/'outputs'):
                self.assertEqual(data_root(), base/'inputs')
                self.assertEqual(runs_root(), base/'outputs')

    def test_windows_job_markers_relocate_without_source_edit(self):
        """Read the same content-addressed tile after moving away from a drive path."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tile = base/'climate-tiles'/'0123456789abcdef'
            tile.mkdir(parents=True)
            (tile/'africa-mean.tif').write_bytes(b'synthetic fixture')
            self.assertEqual(job_folder({'folder':r'Z:\old-project\data\climate-tiles\0123456789abcdef'}, base), tile)
            self.assertEqual(job_folder({'folder':'climate-tiles/0123456789abcdef'}, base), tile)

    def test_traversal_is_not_a_runtime_input(self):
        """Reject archive traversal and arbitrary paths outside the input root."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for name in ['public/data/../../outside', '/public/data/test', r'public\data\test']:
                with self.assertRaises(ValueError):
                    destination(name, base)
            with self.assertRaises(FileNotFoundError):
                job_folder({'folder':'../outside'}, base)

    def test_catalogue_can_be_read_from_external_directory(self):
        """Keep a separately supplied synthetic catalogue unchanged."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            path = base/'catalogue.json'
            path.write_text(json.dumps({'records':[]}))
            before = path.read_bytes()
            self.assertEqual(load_catalogue(base/'code', data_dir=base)['records'], [])
            self.assertEqual(path.read_bytes(), before)

    def bundle(self, path, corrupt=False):
        """Create a tiny fabricated ZIP to exercise integrity and internal exclusion."""
        files = {'public/data/example.bin':b'public fixture',
                 'internal/data/catalogue.json':b'{"records":[]}'}
        records = [{'path':name,'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest()}
                   for name,content in files.items()]
        metadata = json.dumps({'format':1,'files':records}).encode()
        sums = ''.join(r['sha256']+'  '+r['path']+'\n' for r in records)
        sums += hashlib.sha256(metadata).hexdigest()+'  BUNDLE.json\n'
        with zipfile.ZipFile(path, 'w') as archive:
            for name,content in files.items():
                archive.writestr(name, b'corrupted' if corrupt and name.endswith('.bin') else content)
            archive.writestr('BUNDLE.json', metadata)
            archive.writestr('SHA256SUMS', sums)

    def test_verified_install_can_omit_internal_catalogue(self):
        """Install only selected, checked inputs and never silently overwrite them."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.bundle(base/'test.zip')
            count = install(base/'test.zip', base/'inputs', include_internal=False)
            self.assertEqual(count, 1)
            self.assertFalse((base/'inputs/catalogue.json').exists())
            self.assertEqual((base/'inputs/example.bin').read_bytes(), b'public fixture')

    def test_corruption_fails_without_installing_the_bad_file(self):
        """Delete an unverified partial output instead of accepting corrupt data."""
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.bundle(base/'test.zip', corrupt=True)
            with self.assertRaises(ValueError):
                install(base/'test.zip', base/'inputs')
            self.assertFalse((base/'inputs/example.bin').exists())
            self.assertFalse(list((base/'inputs').rglob('*.install-partial')))

    def test_empty_installation_is_not_ready(self):
        """Do not claim readiness or invent environmental inputs for an empty clone."""
        with tempfile.TemporaryDirectory() as temp:
            self.assertFalse(inspect(temp)['ready'])
