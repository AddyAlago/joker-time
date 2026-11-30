"""Behavioral tests for the generated WFF, not just its Python generator."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import math
import re
import sys
import unittest
import zipfile
from copy import deepcopy
from unittest.mock import patch
from lxml import etree as E

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from model import DESIGN,select

class WatchfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=E.parse(str(ROOT/'watchface/src/main/res/raw/watchface.xml'))

    def render_resource(self,date,index,modifiers=True,frequencies=None):
        group_name="BlindPeriod" if index=="blind" else DESIGN["slots"][index]["id"]
        group=self.tree.find(f".//Group[@name='{group_name}']")
        values={'UTC_TIMESTAMP':date.timestamp()*1000,'MINUTE':date.minute,'HOUR_0_23':date.hour,
                'HOUR_1_12':date.hour%12 or 12,'CONFIGURATION.modifiers':'TRUE' if modifiers else 'FALSE'}
        values.update({'CONFIGURATION.frequency_'+kind:(frequencies or {}).get(kind,'normal') for kind in DESIGN['treatments'][1:]})
        def evaluate(expr):
            expr=re.sub(r'\[([^]]+)\]',lambda m:repr(values[m[1]]),expr)
            expr=expr.replace('&&',' and ').replace('||',' or ')
            return eval(expr,{'__builtins__':{}},{'floor':math.floor})
        def descend(node):
            if node.tag=='Image':return node.get('resource')
            if node.tag=='Condition':
                expressions={x.get('name'):x.text for x in node.find('Expressions')}
                for compare in node.findall('Compare'):
                    if evaluate(expressions[compare.get('expression')]):return descend(compare)
                return descend(node.find('Default'))
            for child in node:
                if child.tag in ['PartImage','Image','Condition','Compare','Default']:
                    result=descend(child)
                    if result:return result
        return descend(group)

    def test_generated_wff_matches_model_across_full_day(self):
        start=datetime(2026,11,30,tzinfo=timezone(timedelta(hours=-5)))
        for minute in range(1440):
            date=start+timedelta(minutes=minute,seconds=27)
            for index in range(3):
                self.assertEqual(self.render_resource(date,index),select(date,index)['resource'],(date,index))

    def test_individual_frequency_settings(self):
        kinds=DESIGN['treatments'][1:]
        self.assertEqual(len(self.tree.findall('./UserConfigurations/ListConfiguration')),len(kinds))
        strings=E.parse(str(ROOT/'watchface/src/main/res/values/strings.xml'))
        labels={item.get('name'):item.text for item in strings.findall('string')}
        for setting in self.tree.findall('./UserConfigurations/ListConfiguration'):
            kind=setting.get('id').removeprefix('frequency_')
            for option in setting.findall('ListOption'):
                label=labels[option.get('displayName').removeprefix('@string/')]
                self.assertIn(kind.replace('_',' ').title(),label)
                self.assertIn(option.get('id').title(),label)
        start=datetime(2026,11,30,tzinfo=timezone.utc)
        configurations=[dict.fromkeys(kinds,'off'),dict.fromkeys(kinds,'maximum'),
                        {kind:['off','rare','normal','frequent','maximum'][i%5] for i,kind in enumerate(kinds)}]
        for frequencies in configurations:
            for minute in range(180):
                date=start+timedelta(minutes=minute)
                for index in range(3):
                    expected=select(date,index,frequencies=frequencies)
                    self.assertEqual(self.render_resource(date,index,frequencies=frequencies),expected['resource'])
                    if expected['value'] and all(v=='off' for v in frequencies.values()):
                        self.assertEqual(expected['treatment'],'standard')
                    if expected['value'] and all(v=='maximum' for v in frequencies.values()):
                        self.assertNotEqual(expected['treatment'],'standard')
        # Changing one type cannot suppress or promote any other type.
        for minute in range(1440):
            date=start+timedelta(minutes=minute)
            before=select(date,2,chance=100)
            after=select(date,2,chance=100,frequencies={'gold':'off'})
            if before['treatment']!='gold':self.assertEqual(before,after)
            elif before['value']:self.assertEqual(after['treatment'],'standard')

    def test_treatments_hold_until_each_digit_changes(self):
        start=datetime(2026,11,30,10,0,tzinfo=timezone.utc)
        for minute in range(60):
            date=start+timedelta(minutes=minute)
            for index in range(3):
                first=select(date,index)
                self.assertEqual(first,select(date+timedelta(seconds=59),index))
                if index==0:self.assertEqual(first,select(start,index))
                if index==1:self.assertEqual(first,select(start+timedelta(minutes=(minute//10)*10),index))

    def test_boundaries_and_non_whole_hour_timezones(self):
        for offset in [-5,5.5,5.75]:
            zone=timezone(timedelta(hours=offset))
            for hour in [0,11,12,23]:
                date=datetime(2026,11,30,hour,59,59,tzinfo=zone)
                after=date+timedelta(seconds=1)
                self.assertEqual([select(after,i)['value'] for i in range(3)],[(after.hour%12 or 12),0,0])
                for index in range(3):self.assertEqual(self.render_resource(after,index),select(after,index)['resource'])

    def test_all_zero_art_and_treatments_are_reachable(self):
        zeros=set();treatments=set();modified=0;total=0
        date=datetime(2026,11,1,tzinfo=timezone.utc)
        for minute in range(60*24*7):
            current=date+timedelta(minutes=minute)
            for index in range(3):
                card=select(current,index)
                if card['value']==0:zeros.add(card['resource'][5:])
                else:
                    treatments.add(card['treatment']);total+=1
                    modified+=card['treatment']!='standard'
        self.assertEqual(zeros,set(DESIGN['zeroPool']))
        self.assertEqual(treatments,set(DESIGN['treatments']))
        self.assertLess(abs(modified/total-.35),.035)
        self.assertNotIn('negative',treatments);self.assertNotIn('stone',treatments)

    def test_modifier_setting_does_not_disable_zero_jokers(self):
        for hour in range(24):
            date=datetime(2026,11,30,hour,5,tzinfo=timezone.utc)
            for index in [0,2]:
                self.assertTrue(self.render_resource(date,index,False).endswith('_standard'))
            self.assertEqual(self.render_resource(date,1,False),select(date,1)['resource'])

    def test_blind_period_switches_at_noon_and_midnight(self):
        for hour,minute,expected in [(0,0,'blind_am'),(11,59,'blind_am'),(12,0,'blind_pm'),(23,59,'blind_pm')]:
            date=datetime(2026,11,30,hour,minute,tzinfo=timezone.utc)
            self.assertEqual(self.render_resource(date,'blind'),expected)

    def test_all_resource_references_exist(self):
        resources=ROOT/'watchface/src/main/res/drawable-nodpi'
        refs=self.tree.xpath('//@resource')
        for ref in refs:
            if not ref.startswith('['):self.assertTrue((resources/f'{ref}.png').exists(),ref)

    def test_compact_row_keeps_three_editable_real_data_slots_and_separate_tap_areas(self):
        slots=self.tree.findall('.//ComplicationSlot')
        self.assertEqual({slot.get('slotId') for slot in slots},{'1','2','3'})
        previous_right=None
        for slot in sorted(slots,key=lambda item:float(item.get('x'))):
            self.assertEqual(slot.get('isCustomizable'),'TRUE')
            x=float(slot.get('x'));width=float(slot.get('width'))
            self.assertGreaterEqual(width,96)
            self.assertGreaterEqual(float(slot.get('height')),96)
            if previous_right is not None:self.assertGreaterEqual(x,previous_right)
            previous_right=x+width
            self.assertIsNotNone(slot.find(".//Parameter[@expression='[COMPLICATION.TEXT]']"))
            self.assertFalse(slot.findall(".//Image[@resource='complication_ring']"))

    def test_native_selection_supports_more_than_nine_custom_zero_images(self):
        import generate_wff
        import model
        configured=deepcopy(DESIGN)
        configured['zeroPool']=['back']+[f'joker_{i:02}' for i in range(1,26)]
        scene=E.Element('Scene')
        with patch.object(generate_wff,'DESIGN',configured):generate_wff.cards(scene)
        old_tree=self.tree;self.tree=E.ElementTree(scene);seen=set()
        try:
            with patch.object(model,'DESIGN',configured):
                for minute in range(0,1440*3,10):
                    date=datetime(2026,11,1,tzinfo=timezone.utc)+timedelta(minutes=minute)
                    actual=self.render_resource(date,2)
                    self.assertEqual(actual,model.select(date,2)['resource'])
                    seen.add(actual)
        finally:self.tree=old_tree
        self.assertEqual(seen,{'zero_'+name for name in configured['zeroPool']})

    def test_installer_is_resource_only_and_has_all_native_metadata(self):
        apk=ROOT/'artifacts/joker-time-debug.apk'
        if not apk.exists():self.skipTest('Run python tools/build.py to test the compiled APK.')
        with zipfile.ZipFile(apk) as package:
            files=package.namelist()
            self.assertNotIn('classes.dex',files)
            self.assertIn('res/raw/watchface.xml',files)
            self.assertIn('res/xml/watch_face_info.xml',files)
        self.assertEqual(len(self.tree.findall('.//ComplicationSlot')),3)
        self.assertIsNotNone(self.tree.find(".//AnimationController[@play='ON_NEXT_SECOND']"))

if __name__=='__main__':unittest.main(verbosity=2)
