import hashlib
import tempfile
import unittest
from pathlib import Path
from photosort_core import (create_plan, apply_plan, undo_journal, reassign_review,
                            load_plan, list_pictures, category_name)
from verify_wheels import verify, wheel_info

def fake(path,cats):
    if 'ambig' in path.name:
        return [('Cars',.26),('Women',.255)]
    if 'low' in path.name:
        return [('Cars',.10),('Women',.09)]
    return [('Cars',.32),('Women',.18)]

class Core(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        for name in ('car.jpg','ambig.jpg','low.jpg'):
            (self.root/name).write_bytes(name.encode())
    def tearDown(self): self.temp.cleanup()
    def test_inventory(self): self.assertEqual(3,len(list_pictures(self.root)))
    def test_scan_no_move(self):
        create_plan(self.root,fake);self.assertTrue((self.root/'car.jpg').exists())
    def test_review(self):
        p=create_plan(self.root,fake);m={Path(x['source']).name:x for x in p['entries']}
        self.assertEqual('Needs_Review',m['ambig.jpg']['category'])
        self.assertEqual('low_similarity',m['low.jpg']['reason'])
    def test_move_and_undo(self):
        p=create_plan(self.root,fake);r=apply_plan(self.root,p)
        self.assertEqual(3,r['moved']);self.assertEqual(3,undo_journal(self.root,r['journal'])['restored'])
    def test_review_reassign_undo(self):
        p=create_plan(self.root,fake);apply_plan(self.root,p);p=load_plan(self.root)
        i=[i for i,e in enumerate(p['entries']) if Path(e['source']).name=='ambig.jpg']
        r=reassign_review(self.root,i,'Sportscars');self.assertEqual(1,r['moved'])
        self.assertEqual(1,undo_journal(self.root,r['journal'])['restored'])
    def test_collision(self):
        out=self.root/'_Organized/Cars';out.mkdir(parents=True);(out/'car.jpg').write_bytes(b'old')
        apply_plan(self.root,create_plan(self.root,fake))
        self.assertEqual(b'old',(out/'car.jpg').read_bytes());self.assertTrue((out/'car__2.jpg').is_file())
    def test_modified_file_skip(self):
        p=create_plan(self.root,fake);(self.root/'car.jpg').write_bytes(b'changed')
        self.assertEqual(2,apply_plan(self.root,p)['moved'])
    def test_modified_destination_undo_skip(self):
        r=apply_plan(self.root,create_plan(self.root,fake))
        (self.root/'_Organized/Cars/car.jpg').write_bytes(b'other')
        self.assertEqual(2,undo_journal(self.root,r['journal'])['restored'])
    def test_discover(self):
        called=[]
        def discovery(p):called.append(p.name);return ['Dragons']
        p=create_plan(self.root,fake,discover=discovery,discover_min_count=2)
        self.assertIn('Dragons',p['categories'])
        create_plan(self.root,fake,discover=discovery);self.assertEqual(3,len(called))
    def test_unsafe(self): self.assertEqual('',category_name('../'))
    def test_symlinks(self):
        link=self.root/'alias.jpg'
        try:link.symlink_to(self.root/'car.jpg')
        except OSError:self.skipTest('symlinks disallowed')
        self.assertNotIn(link,list_pictures(self.root))
    def test_wrong_root(self):
        p=create_plan(self.root,fake)
        with tempfile.TemporaryDirectory() as other:
            with self.assertRaises(ValueError):apply_plan(other,p)
    def test_wheel_hash(self):
        wheel=self.root/'wheelhouse';wheel.mkdir();file=wheel/'example-1.0-py3-none-any.whl';file.write_bytes(b'bytes')
        digest=hashlib.sha256(b'bytes').hexdigest()
        source=lambda name,version:{'urls':[{'filename':file.name,'digests':{'sha256':digest}}]}
        lock=self.root/'lock.txt';verify(wheel,self.root/'cache',lock,fetch=source)
        self.assertIn(digest,lock.read_text());file.write_bytes(b'tampered')
        with self.assertRaises(RuntimeError):verify(wheel,self.root/'cache',lock,fetch=source)
    def test_wheel_filename(self):self.assertEqual(('pillow','11.0.0'),wheel_info('pillow-11.0.0-cp311-cp311-win_amd64.whl'))

if __name__=='__main__':unittest.main()
