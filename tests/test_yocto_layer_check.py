import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "yocto_layer_check.py"
def run(*a): return subprocess.run([sys.executable, str(CLI), *a], capture_output=True, text=True)
class T(unittest.TestCase):
    def test_sample_layer(self):
        r = run(str(ROOT/"examples/meta-demo"))
        self.assertEqual(r.returncode, 1)
        for code in ("volatile-variable","autorev","missing-lic-checksum","bbappend-no-local-recipe"):
            self.assertIn(code, r.stdout)
    def test_json(self):
        r = run("--format","json",str(ROOT/"examples/meta-demo"))
        d = json.loads(r.stdout); self.assertEqual(d["recipes"],2); self.assertEqual(d["bbappends"],1)
    def test_clean_layer(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/"conf").mkdir()
            (p/"conf/layer.conf").write_text('BBPATH .= ":${LAYERDIR}"\nBBFILES += "x"\nBBFILE_COLLECTIONS += "x"\nLAYERSERIES_COMPAT_x = "scarthgap"\n')
            r=run(td); self.assertEqual(r.returncode,0); self.assertIn("No issues",r.stdout)
    def test_missing_dir(self):
        r=run("/nonexistent-xyz"); self.assertEqual(r.returncode,2); self.assertIn("not a directory",r.stderr)
    def test_missing_layer_conf(self):
        with tempfile.TemporaryDirectory() as td:
            r=run(td); self.assertEqual(r.returncode,1); self.assertIn("missing-layer-conf",r.stdout)
    def test_comment_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/"conf").mkdir(); (p/"conf/layer.conf").write_text('BBPATH="x"\nBBFILES="x"\nBBFILE_COLLECTIONS="x"\nLAYERSERIES_COMPAT_x="s"\n')
            (p/"a_1.0.bb").write_text('# PV="${DATE}"\nLICENSE="CLOSED"\n')
            r=run(td); self.assertEqual(r.returncode,0)
if __name__=="__main__": unittest.main()
