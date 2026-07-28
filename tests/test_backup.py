import os,tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from homelab_backup import run_backup,verify,restore

class TestBackup(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/'src'; src.mkdir(); (src/'config.txt').write_text('hello')
            dest=root/'backups'; cfg=root/'backup.toml'
            cfg.write_text("\n".join(["[backup]", "name=\"lab\"", f"destination=\"{dest.as_posix()}\"", "keep=2", "", "[[source]]", "name=\"configs\"", f"path=\"{src.as_posix()}\"", ""]))
            archive=run_backup(cfg); self.assertTrue(verify(archive))
            out=root/'restore'; restore(archive,out)
            self.assertEqual((out/'lab'/'files'/'configs'/'config.txt').read_text(),'hello')

if __name__=='__main__': unittest.main()
