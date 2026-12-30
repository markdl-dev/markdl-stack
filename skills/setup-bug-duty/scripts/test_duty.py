import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from duty import discover, main, select, dispatch, read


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

    def test_incremental_scan(self):
        self.cfg.update(start=42, gh='gh')
        start = '2026-01-01T00:00:00Z'
        recent = '2026-01-05T00:00:00Z'
        anchor = dict(number=42, branch='main', merged_at=start, merge_commit_sha='c'*40)
        old = dict(updated_at=start, merged_at=None)
        merged = dict(number=2, updated_at=recent, merged_at=recent, merge_commit_sha='b'*40)
        self.state.update(cursor=recent, pending=self.events[:1])
        pages = [anchor, [dict(old, updated_at=recent)]*100, [merged]+[old]*99]
        with patch('duty.sp.check_output', side_effect=list(map(json.dumps, pages))) as api:
            result = discover(self.cfg, self.state)
            self.assertEqual(api.call_count, 3)
            self.assertIn('sort=updated', api.call_args.args[0][4])
            self.assertEqual(result, [self.events[0], '42:'+'c'*40, self.events[1]])

    def test_paused_tick(self):
        import os
        previous = os.umask(0o077)
        self.addCleanup(os.umask, previous)
        with patch('duty.Path.home', return_value=self.root), patch('duty.sys.platform', 'darwin'), \
                patch('duty.os.getuid', return_value=self.root.stat().st_uid), \
                patch('duty.loaded', return_value=False), patch('duty.shutil.which', return_value='/bin/gh'), \
                patch('duty.sp.run'), patch('duty.discover') as scan:
            (self.root/'Library'/'LaunchAgents').mkdir(parents=True)
            with patch('sys.argv', ['duty', 'install', 'demo/app', '--start', '42']):
                main()
            scan.reset_mock()
            for command in ('pause', 'run'):
                with patch('sys.argv', ['duty', command, 'demo/app']):
                    main()
            scan.assert_not_called()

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
