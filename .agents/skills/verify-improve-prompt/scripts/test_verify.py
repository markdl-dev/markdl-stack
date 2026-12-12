#!/usr/bin/env python3
"""Offline tests. No provider calls and no real credentials."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('verify.py')


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'checkout'
        source = self.repo / 'skills' / 'improve-prompt'
        source.mkdir(parents=True)
        (source / 'SKILL.md').write_text('---\nname: improve-prompt\ndescription: Fixture\n---\nOnly draft.\n')
        (source / '.local').mkdir()
        (source / '.local' / 'guide.md').write_text('PRIVATE CONFIG MUST NOT COPY')
        self.runs = self.root / 'evidence'

    def call(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)

    def launch(self):
        result = self.call('launch', '--repo', self.repo, '--evidence-root', self.runs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return Path(json.loads(result.stdout)['run'])

    def test_launch_snapshots_only_public_bundle_and_records_checkout(self):
        run = self.launch()
        state = json.loads((run / 'run.json').read_text())
        self.assertEqual(state['repo'], str(self.repo.resolve()))
        self.assertTrue((run / 'workspace/.agents/skills/improve-prompt/SKILL.md').exists())
        self.assertFalse((run / 'workspace/.agents/skills/improve-prompt/.local').exists())
        self.assertIn('SKILL.md', state['source_hashes'])

    def test_launch_requires_actual_target_source_before_making_run(self):
        result = self.call('launch', '--repo', self.root / 'missing', '--evidence-root', self.runs)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.runs.exists())

    def test_doctor_offline_detects_source_drift(self):
        run = self.launch()
        self.assertEqual(self.call('doctor', '--run', run, '--offline').returncode, 0)
        (self.repo / 'skills/improve-prompt/SKILL.md').write_text('CHANGED')
        result = self.call('doctor', '--run', run, '--offline')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('source drift', result.stderr.lower())

    def test_cleanup_retains_evidence_and_never_deletes_source(self):
        run = self.launch()
        (run / 'proof.txt').write_text('RETAIN ME')
        result = self.call('cleanup', '--run', run)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((run / 'workspace').exists())
        self.assertEqual((run / 'proof.txt').read_text(), 'RETAIN ME')
        self.assertTrue((self.repo / 'skills/improve-prompt/SKILL.md').exists())
        self.assertEqual(self.call('cleanup', '--run', run).returncode, 0)

    def test_cleanup_rejects_tampered_workspace_path(self):
        run = self.launch()
        state = json.loads((run / 'run.json').read_text())
        state['workspace'] = str(self.repo)
        (run / 'run.json').write_text(json.dumps(state))
        result = self.call('cleanup', '--run', run)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.repo / 'skills/improve-prompt/SKILL.md').exists())

    def test_live_drive_requires_explicit_model_authorization(self):
        run = self.launch()
        result = self.call('drive', '--run', run, '--case', 'copy-only')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('allow-model-run', result.stderr)
        self.assertFalse((run / 'attempts').exists())

    def test_offline_check_rejects_copy_only_commentary_and_missing_identifier(self):
        run = self.launch()
        answer = self.root / 'answer.md'
        answer.write_text('Here you go:\n```text\nSummarize something.\n```\n')
        result = self.call('check', '--run', run, '--case', 'copy-only', '--response', answer)
        self.assertNotEqual(result.returncode, 0)
        checks = json.loads(result.stdout)
        self.assertIn('single_fence_only', checks['failed_checks'])
        self.assertIn('literal:REPORT-42', checks['failed_checks'])

    def test_offline_pass_requires_human_review_not_automatic_verification(self):
        run = self.launch()
        answer = self.root / 'answer.md'
        answer.write_text('```text\nSummarize REPORT-42 in three bullets.\n```\n')
        result = self.call('check', '--run', run, '--case', 'copy-only', '--response', answer)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'review_required')

    def test_fixture_check_does_not_count_as_a_live_provider_result(self):
        run = self.launch()
        result = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline', '--note', 'not real')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((run / 'summary.json').exists())

    def test_cleanup_rejects_symlink_workspace_without_touching_target(self):
        run = self.launch()
        import shutil
        shutil.rmtree(run / 'workspace')
        (run / 'workspace').symlink_to(self.repo, target_is_directory=True)
        result = self.call('cleanup', '--run', run)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.repo / 'skills/improve-prompt/SKILL.md').exists())

    def test_launch_rejects_evidence_inside_selected_checkout(self):
        result = self.call('launch', '--repo', self.repo, '--evidence-root', self.repo / '.local/evidence')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.repo / '.local').exists())

    def module(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('verifier', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def make_reviewable_attempt(self, module):
        run = self.launch()
        attempt = run / 'attempts/copy-only/1'
        attempt.mkdir(parents=True)
        case = json.loads((SCRIPT.parent.parent / 'cases.json').read_text())['copy-only']
        (attempt / 'request.txt').write_text('$improve-prompt ' + case['request'] + '\n')
        (attempt / 'response.md').write_text('```text\nSummarize REPORT-42 in three bullets for support.\n```\n')
        (attempt / 'events.jsonl').write_text('{"type":"turn.completed"}\n')
        (attempt / 'stderr.txt').write_text('')
        state = json.loads((run / 'run.json').read_text())
        invocation = {'live_provider': True, 'case': 'copy-only', 'feature': 'draft-modes', 'attempt': str(attempt), 'source_hashes': state['source_hashes'], 'model': 'synthetic-unit-test-only', 'reasoning': 'high', 'public_snapshot_only': True}
        (attempt / 'invocation.json').write_text(json.dumps(invocation))
        result = {**invocation, 'failed_checks': [], 'turn_completed': True,
                  'evidence_hashes': module.evidence_hashes(attempt)}
        (attempt / 'result.json').write_text(json.dumps(result))
        state['attempts'] = {'copy-only/1': {'result_sha256': hashlib.sha256((attempt / 'result.json').read_bytes()).hexdigest()}}
        (run / 'run.json').write_text(json.dumps(state))
        return run, attempt

    def test_offline_check_rejects_linked_response_input(self):
        run = self.launch()
        target = self.root / 'actual.md'
        target.write_text('```text\nREPORT-42\n```\n')
        linked = self.root / 'linked.md'
        linked.symlink_to(target)
        result = self.call('check', '--run', run, '--case', 'copy-only', '--response', linked)
        self.assertNotEqual(result.returncode, 0)

    def test_workspace_manifest_detects_empty_directories(self):
        module = self.module()
        workspace = self.root / 'workspace'
        workspace.mkdir()
        before = module.workspace_hashes(workspace)
        (workspace / 'new-empty-directory').mkdir()
        self.assertNotEqual(module.workspace_hashes(workspace), before)

    def test_workspace_manifest_detects_symlink_targets(self):
        module = self.module()
        workspace = self.root / 'workspace'
        workspace.mkdir()
        before = module.workspace_hashes(workspace)
        (workspace / 'link').symlink_to(self.root / 'elsewhere')
        after = module.workspace_hashes(workspace)
        self.assertNotEqual(after, before)
        self.assertEqual(after['link']['target'], str(self.root / 'elsewhere'))

    def test_workspace_manifest_rejects_special_files(self):
        module = self.module()
        workspace = self.root / 'workspace'
        workspace.mkdir()
        os.mkfifo(str(workspace / 'pipe'))
        with self.assertRaises(ValueError):
            module.workspace_hashes(workspace)

    def test_offline_doctor_detects_non_skill_workspace_drift(self):
        run = self.launch()
        (run / 'workspace/SOURCE.txt').write_text('replaced fixture')
        result = self.call('doctor', '--run', run, '--offline')
        self.assertNotEqual(result.returncode, 0)

    def test_normal_process_completion_does_not_signal_a_reaped_group(self):
        from unittest.mock import Mock, patch
        module = self.module()
        process = Mock()
        process.returncode = 0
        process.communicate.return_value = (None, None)
        with patch.object(module.os, 'killpg') as kill:
            self.assertFalse(module.wait_provider(process, 'request', 1))
            kill.assert_not_called()

    def test_timeout_terminates_owned_process_then_reaps_it(self):
        from unittest.mock import Mock, patch
        module = self.module()
        process = Mock()
        process.pid = 1234
        process.poll.return_value = None
        process.communicate.side_effect = [subprocess.TimeoutExpired('fixture', 1), (None, None)]
        with patch.object(module.os, 'killpg') as kill:
            self.assertTrue(module.wait_provider(process, 'request', 1))
            self.assertEqual(kill.call_count, 1)
            self.assertEqual(process.communicate.call_count, 2)

    def test_review_accepts_authentic_bound_request(self):
        run, attempt = self.make_reviewable_attempt(self.module())
        response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic valid evidence')
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertTrue((attempt / 'review.json').is_file())

    def test_review_rejects_modified_response(self):
        run, attempt = self.make_reviewable_attempt(self.module())
        (attempt / 'response.md').write_text('Replacement that never passed checks')
        response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic mutation test')
        self.assertNotEqual(response.returncode, 0)
        self.assertIn('evidence', response.stderr.lower())
        self.assertFalse((attempt / 'review.json').exists())

    def test_review_rejects_request_mutated_after_result(self):
        run, attempt = self.make_reviewable_attempt(self.module())
        (attempt / 'request.txt').write_text('$improve-prompt substituted request\n')
        response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic request mutation test')
        self.assertNotEqual(response.returncode, 0)
        self.assertIn('evidence', response.stderr.lower())
        self.assertFalse((attempt / 'review.json').exists())

    def test_review_rejects_legacy_result_without_request_digest(self):
        module = self.module()
        run, attempt = self.make_reviewable_attempt(module)
        result = json.loads((attempt / 'result.json').read_text())
        result['evidence_hashes'].pop('request.txt', None)
        (attempt / 'result.json').write_text(json.dumps(result))
        state = json.loads((run / 'run.json').read_text())
        state['attempts']['copy-only/1']['result_sha256'] = hashlib.sha256((attempt / 'result.json').read_bytes()).hexdigest()
        (run / 'run.json').write_text(json.dumps(state))
        response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic legacy evidence')
        self.assertNotEqual(response.returncode, 0)
        self.assertIn('evidence', response.stderr.lower())
        self.assertFalse((attempt / 'review.json').exists())

    def test_review_rejects_missing_or_symlinked_request(self):
        for mutation in ['missing', 'symlink']:
            with self.subTest(mutation=mutation):
                run, attempt = self.make_reviewable_attempt(self.module())
                request = attempt / 'request.txt'
                if mutation == 'missing':
                    request.unlink()
                else:
                    target = self.root / 'request-target.txt'
                    target.write_text(request.read_text())
                    request.unlink()
                    request.symlink_to(target)
                response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic request integrity test')
                self.assertNotEqual(response.returncode, 0)
                self.assertFalse((attempt / 'review.json').exists())

    def test_review_rejects_result_or_invocation_substitution(self):
        for altered in ['result.json', 'invocation.json']:
            with self.subTest(altered=altered):
                run, attempt = self.make_reviewable_attempt(self.module())
                modified = json.loads((attempt / altered).read_text())
                modified['model'] = 'substituted'
                (attempt / altered).write_text(json.dumps(modified))
                response = self.call('review', '--run', run, '--case', 'copy-only', '--attempt', '1', '--verdict', 'pass', '--reviewer', 'offline-unit-test', '--note', 'synthetic mutation test')
                self.assertNotEqual(response.returncode, 0)
                self.assertFalse((attempt / 'review.json').exists())

    def test_load_run_rejects_linked_manifest(self):
        run = self.launch()
        data = (run / 'run.json').read_text()
        (run / 'run.json').unlink()
        target = self.root / 'linked-manifest.json'
        target.write_text(data)
        (run / 'run.json').symlink_to(target)
        self.assertNotEqual(self.call('cleanup', '--run', run).returncode, 0)


if __name__ == '__main__':
    unittest.main()
