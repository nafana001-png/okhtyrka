"""Coalesce unchanged health writes, not checks. Never suppress a state transition."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import subprocess
import sys
import unittest

KEYS = ('ok', 'powerVerified', 'date', 'bannerGeneratedAt')
MIN_WRITE_INTERVAL = timedelta(minutes=10)

def keep_previous(previous, current):
    # Missing/malformed metadata or changes always publish fresh status.
    if not isinstance(previous, dict) or not isinstance(current, dict):
        return False
    if any(k not in previous or k not in current or previous[k] != current[k] for k in KEYS):
        return False
    if any(type(current[k]) is not bool for k in ('ok','powerVerified')):
        return False
    try:
        old=datetime.fromisoformat(previous['checkedAt'])
        new=datetime.fromisoformat(current['checkedAt'])
        if old.tzinfo is None or new.tzinfo is None:
            return False
        age=new-old
    except (KeyError,TypeError,ValueError):
        return False
    return timedelta(0) <= age < MIN_WRITE_INTERVAL

def decision():
    try:
        previous=json.loads(subprocess.check_output(['git','show','HEAD:review/health.json'],stderr=subprocess.DEVNULL,text=True))
        current=json.loads(Path('review/health.json').read_text(encoding='utf-8'))
    except (OSError,ValueError,subprocess.CalledProcessError):
        return 'publish'
    return 'keep' if keep_previous(previous,current) else 'publish'

class HealthTests(unittest.TestCase):
    def setUp(self):
        self.old={'ok':True, 'powerVerified':True, 'date':'2026-12-26', 'bannerGeneratedAt':'2026-12-26T06:00:00+02:00','checkedAt':'2026-12-26T07:00:00+02:00'}
        self.new={**self.old,'checkedAt':'2026-12-26T07:09:59+02:00'}
    def test_unchanged(self):
        self.assertTrue(keep_previous(self.old,self.new))
        self.assertFalse(keep_previous(self.old,{**self.new,'checkedAt':'2026-12-26T07:10:00+02:00'}))
    def test_transition(self):
        for k,v in [('ok',False),('powerVerified',False),('date','2026-12-27'),('bannerGeneratedAt','2026-12-26T07:02:00+02:00')]:
            self.assertFalse(keep_previous(self.old,{**self.new,k:v}))
    def test_bad_status(self):
        self.assertFalse(keep_previous({},self.new))
        self.assertFalse(keep_previous(self.old,{**self.new,'checkedAt':'unknown'}))
        self.assertFalse(keep_previous(self.old,{**self.new,'checkedAt':'2026-12-26T06:59:00+02:00'}))
        self.assertFalse(keep_previous(self.old,{**self.new,'checkedAt':'2026-12-26T07:05:00'}))
    def test_recovery(self):
        self.assertFalse(keep_previous({**self.old,'ok':False,'powerVerified':False},self.new))

if __name__=='__main__':
    if '--self-test' in sys.argv:
        unittest.main(argv=[sys.argv[0]])
    else:
        print(decision())
