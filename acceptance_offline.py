import unittest
from dependency_rules import recommendations
from compatibility_profiles import encode_profile, decode_profile, match_profile

class OfflineRules(unittest.TestCase):
    def test_import_is_not_proof(self):
        found=recommendations(["VCRUNTIME140.dll"],"")
        self.assertIn(("vcrun2022","possible"),found)
        self.assertNotIn(("vcrun2022","confirmed"),found)

    def test_missing_and_unknown(self):
        found=recommendations([], 'err:module:import_dll Library VCRUNTIME140.dll (which is needed by app.exe) not found')
        self.assertIn(("vcrun2022","confirmed"),found)
        self.assertEqual(list(recommendations(["unknown.dll"],"network disconnected")),[])

    def test_profile(self):
        identity=dict(name="Editor",developer="Maker",version="2",arch="x86",sha256="a"*64)
        settings=dict(graphics="auto",dependencies=["vcrun2022"])
        p=decode_profile(encode_profile(identity,settings))
        self.assertEqual(match_profile(p,identity),"exact")
        self.assertEqual(match_profile(p,dict(identity,sha256="b"*64,version="3")),"suggested")
        self.assertEqual(match_profile(p,dict(identity,sha256="b"*64,arch="x64")),"none")
        with self.assertRaises(ValueError):encode_profile(identity,dict(settings,command="/bin/sh"))
        with self.assertRaises(ValueError):decode_profile('{"version":999}')

if __name__=="__main__":unittest.main()
