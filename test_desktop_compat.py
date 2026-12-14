"""Portable regression checks. No external binaries, accounts or network required."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop_compat import MISA_SETUP, WPF_VERBS, requirements, private_desktop, runtime_hints
from isolation import wrap


class DesktopCompatibility(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.exe = self.root / 'Миса Setup.exe'

    def test_digest_not_filename(self):
        self.assertEqual(requirements(self.exe, '0'*64, []), [])
        self.assertEqual(requirements(self.exe, MISA_SETUP, []), list(WPF_VERBS))

    def test_managed_sidecar(self):
        config = self.exe.with_name(self.exe.name + '.config')
        config.write_text('<supportedRuntime sku=".NETFramework,Version=v4.8"/>', encoding='utf-16')
        self.assertEqual(requirements(self.exe, '', ['MSCOREE.DLL']), ['dotnet48'])
        self.assertFalse(requirements(self.exe, '', []))
        config.write_text('<supportedRuntime sku=".NETFramework,Version=v4.8.1"/>')
        self.assertFalse(requirements(self.exe, '', ['mscoree.dll']))

    def test_desktop_does_not_follow_links(self):
        users = self.root / 'drive_c/users'
        desktop = users / 'user/Desktop'
        desktop.parent.mkdir(parents=True)
        other = self.root / 'outside'
        other.mkdir()
        (other / 'file').touch()
        desktop.symlink_to(other)
        (users / 'linked').symlink_to(self.root)
        private_desktop(self.root)
        self.assertTrue(desktop.is_dir() and not desktop.is_symlink())
        self.assertFalse(list(desktop.iterdir()))
        self.assertTrue((other / 'file').exists())
        (desktop / 'existing').touch()
        private_desktop(self.root)
        self.assertTrue((desktop / 'existing').exists())

    @patch('isolation.shutil.which', return_value='/usr/bin/bwrap')
    def test_network_opt_in(self, _):
        cfg = dict(exe=str(self.exe), prefix=str(self.root/'prefix'))
        args = wrap(self.root,cfg,['wine'])
        self.assertIn('--unshare-net',args)
        self.assertNotIn('/run/systemd/resolve/stub-resolv.conf',args)
        cfg['network'] = True
        args = wrap(self.root,cfg,['wine'])
        self.assertNotIn('--unshare-net',args)
        self.assertNotIn('/run',args)
        resolver = Path('/etc/resolv.conf').resolve()
        if resolver == Path('/run/systemd/resolve/stub-resolv.conf'):
            i=args.index(str(resolver))
            self.assertEqual(args[i-1:i+2],['--ro-bind',str(resolver),str(resolver)])

    def test_wpf_signatures(self):
        for line in ['FontFamily.get_FirstFontFamily()', 'TypefaceMap.MapUnresolvedCharacters']:
            self.assertIn('arial',runtime_hints([line],[])[1])
        self.assertEqual(runtime_hints(['XF86VidModeSetGamma'],[])[1],['wpf_desktop'])
        self.assertFalse(runtime_hints(['Wine Mono is not installed'],[])[1])
        self.assertEqual(runtime_hints(['Wine Mono is not installed'],['dotnet48'])[1],['dotnet48'])
        self.assertEqual(runtime_hints([],[]),([],[]))


if __name__ == '__main__':
    unittest.main()
