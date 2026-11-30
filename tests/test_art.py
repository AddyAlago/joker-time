"""Check the local-art contract without downloading or bundling any artwork."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import card_art

class LocalArtTests(unittest.TestCase):
    def test_missing_pack_builds_original_placeholders(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(card_art,'ART_DIR',Path(directory)):
            for suit in card_art.SUITS:
                for value in range(1,13):
                    image=card_art.rank_card(value,suit)
                    self.assertEqual(image.size,(71,95));self.assertEqual(image.mode,'RGBA')
            hashes=set()
            for name in ['back',*card_art.JOKERS]:
                image=card_art.zero_card(name)
                self.assertEqual(image.size,(71,95));hashes.add(image.tobytes())
            self.assertEqual(len(hashes),10)

    def test_import_matches_rank_and_zero_slot_and_normalizes_size(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(card_art,'ART_DIR',Path(directory)):
            root=Path(directory)
            for path,color in [('cards/hearts/12.png','#336699'),('zeros/joker_03.png','#993366')]:
                target=root/path;target.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGB',(142,190),color).save(target)
            card=card_art.rank_card(12,'Hearts')
            self.assertEqual(card.getpixel((35,47)),(51,102,153,255))
            self.assertEqual(card_art.zero_card('joker_03').getpixel((35,47)),(153,51,102,255))
            self.assertNotEqual(card_art.rank_card(11,'Hearts').tobytes(),card.tobytes())

    def test_seals_are_transparent_layers_at_card_size(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(card_art,'ART_DIR',Path(directory)):
            for color in ['gold','red','blue','purple']:
                image=card_art.seal(color)
                self.assertEqual(image.size,(71,95));self.assertEqual(image.getpixel((0,0))[3],0)
                self.assertGreater(image.getpixel((27,34))[3],0)

if __name__=='__main__':unittest.main(verbosity=2)
