import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from duty import select, dispatch, read


class Scheduler(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = dict(repo='demo/app', branch='main', models={}, mode='both', live=False)
        self.state = dict(held=[], done={})
        self.events = ['1:' + 'a'*40, '2:' + 'b'*40]

    def run_tick(self):
        dispatch(self.root, self.cfg, self.state, self.events)

    def controller(self, code):
        file = self.root/'controller'
        file.write_text('#!/usr/bin/env python3\n' + code)
        file.chmod(0o700)
        self.cfg['live'] = hashlib.sha256(file.read_bytes()).hexdigest()

    def test_backlog(self):
        rows = ['2026-01-01T00:00:00Z\t0\t'+'c'*40]
        for key in self.events[::-1]:
            rows.append('2026-01-02T00:00:00Z\t' + key.replace(':', '\t'))
        with self.assertRaises(SystemExit):
            select('\n'.join(rows), 1)
        rows[-1] = rows[-1].replace('01-02','01-01').replace('00:00:00','00:00:01')
        self.assertEqual(select('\n'.join(rows+rows), 1), self.events)
        with self.assertRaises(SystemExit):
            select('\n'.join(rows), 3)

    def test_idle_and_observe(self):
        with patch('duty.sp.Popen') as launch:
            self.run_tick()
            self.assertEqual(self.state['pending'], self.events)
            self.state['done'] = dict.fromkeys(self.events)
            self.cfg['live'] = True
            self.run_tick()
            launch.assert_not_called()

    def test_wrong_receipt(self):
        self.controller('print("{}")')
        with self.assertRaises(SystemExit):
            self.run_tick()
        state = read(self.root/'state.json')
        self.assertEqual(state['held'], self.events[:1])
        self.assertFalse(state['done'])

    def test_incompatible_outcome(self):
        for mode, outcome in [('issues-only','draft'), ('prs-only','tracked')]:
            self.cfg['mode'] = mode
            self.controller("""import json,sys
r=json.load(sys.stdin)
print(json.dumps(dict(r,outcome='%s',evidence='fixture')))
""" % outcome)
            with self.assertRaises(SystemExit):
                self.run_tick()
        self.assertEqual(self.state['held'], self.events)
        self.assertFalse(self.state['done'])

    def test_invalid_evidence(self):
        for value in [True, '  ']:
            self.controller("""import json,sys
r=json.load(sys.stdin)
print(json.dumps(dict(r,outcome='clean',evidence=%r)))
""" % value)
            with self.assertRaises(SystemExit):
                self.run_tick()
        self.assertEqual(self.state['held'], self.events)

    def test_controller_change(self):
        self.controller('print("{}")')
        (self.root/'controller').write_text('changed')
        with self.assertRaises(SystemExit):
            self.run_tick()

    def test_replay(self):
        self.controller("""import json,sys
r=json.load(sys.stdin)
assert r['mode']=='both'
print(json.dumps(dict(repo=r['repo'],event=r['event'],outcome='clean',evidence='fixture')))
""")
        self.run_tick()
        self.run_tick()
        self.run_tick()
        self.assertEqual(list(self.state['done']), self.events)
        self.assertEqual(self.state['pending'], [])


if __name__ == '__main__':
    unittest.main()
