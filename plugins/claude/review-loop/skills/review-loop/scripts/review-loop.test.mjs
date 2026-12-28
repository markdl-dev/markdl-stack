import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync, existsSync, rmSync, mkdirSync, symlinkSync, realpathSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { assess, assessmentResult, finish, resume } from './convergence.mjs';
const dir = dirname(fileURLToPath(import.meta.url));
const isCodex = existsSync(join(dir, 'review-loop-state.mjs'));
const canonicalTmpdir = realpathSync(tmpdir());
const helper = join(dir, isCodex ? 'review-loop-state.mjs' : 'run-review-pass.mjs');
const check = (id, result = 'fail') => ({ id, result, evidence: `Regression ${id}: expected correct behavior; observed ${result}.` });
const closed = (id, checks = [check('repro', 'pass')]) => ({ id, checks });
const f = (id, extra = {}) => ({ id, priority: 'P2', action: 'fix', evidence: `Demonstrated failure in ${id}`, checks: [check('repro')], ...extra });
const initial = () => ({ status: 'review_ready', pass: 1, report: 'pass-01.md' });
function round(state, findings, before, after) {
  state = assess(state, { findings }, before);
  state = finish(state, 'ready_for_rereview', after, `resolution-${state.pass}`);
  return { ...state, status: 'review_ready', pass: state.pass + 1 };
}

test('semantic recurrence and conflicting remedies stop before edits', () => {
  const s = round(initial(), [f('same-root')], 'A', 'B');
  let stopped = assess(s, { findings: [f('same-root')] }, 'B');
  assert.equal(stopped.status, 'convergence_blocked');
  assert.deepEqual(stopped.convergence.stop.evidence[0].earlier_passes, [1]);
  assert.equal(assess(s, { findings: [f('other-root', { conflicts_with: ['same-root'] })], resolved: [closed('same-root')] }, 'B').status, 'convergence_blocked');
});
test('consecutive attempts with new evidence still stop when no issue retires', () => {
  let s = round(initial(), [f('same')], 'A', 'B');
  s = round(s, [f('same', { new_evidence: 'Reachable caller two' })], 'B', 'C');
  s = assess(s, { findings: [f('same', { new_evidence: 'Reachable caller three' })] }, 'C');
  assert.equal(s.status, 'convergence_blocked');
  assert.match(s.convergence.stop.reason, /without verified progress/);
});
test('unrelated closures cannot hide two stalled attempts on one issue', () => {
  const check = result => [{ id: 'repro', result, evidence: `Targeted regression: ${result}` }];
  let s = initial();
  for (let pass = 1; pass <= 3; pass++) {
    s = { ...s, pass, status: 'review_ready' };
    s = assess(s, {
      findings: [
        f('core', { new_evidence: `New claim ${pass}`, checks: check('fail') }),
        f(`minor-${pass}`, { checks: check('fail') }),
      ],
      resolved: pass > 1 ? [{ id: `minor-${pass - 1}`, checks: check('pass') }] : [],
    }, `before-${pass}`);
    if (pass < 3) s = finish(s, 'ready_for_rereview', `after-${pass}`, `resolution-${pass}`);
  }
  assert.equal(s.status, 'convergence_blocked');
  assert.equal(s.convergence.stop.evidence[0].id, 'core');
  assert.deepEqual(s.convergence.stop.evidence[0].attempt_passes, [1, 2, 3]);
});
const reassessment = {
  analysis: 'The cases exercise one parser. A shared boundary check covers all remaining variants.',
  next_step: 'Fix that boundary once and run the retained cases.',
};

test('three low-yield passes pause both helpers before edits and preserve the assessment', t => {
  const h = fixture(t);
  for (let pass = 1; pass <= 3; pass++) {
    h.review();
    const findings = [f('case-' + pass, { family: 'parser', component: 'creator', material: false })];
    const result = h.assessment(findings);
    if (pass < 3) {
      assert.equal(result.status, 'assessment_ready');
      h.resolve('ready_for_rereview', 'change-' + pass);
      continue;
    }
    assert.equal(result.status, 'reassessment_required');
    assert.equal(result.branch_ready, false);
    assert.deepEqual(result.signals.map(s => s.kind).sort(),
      ['component_concentration', 'diminishing_returns', 'recurring_family']);
    assert.deepEqual(h.assessment(findings), result);
    assert.equal(existsSync(join(h.loop, 'checkpoint.json')), false);
    const decision = [{ ...findings[0], action: 'defer' }];
    const deferred = { analysis: 'Low impact edge case outside the supported format.',
      next_step: 'Document the unsupported case and follow up with the parser owner.' };
    assert.equal(h.assessment(decision, { reassessment: deferred }).status, 'assessment_ready');
    const last = JSON.parse(readFileSync(join(h.loop, 'state.json'))).convergence.rounds.at(-1);
    assert.deepEqual(last.reassessment, deferred);
    assert.equal(last.findings[0].action, 'defer');
    assert.equal(h.resolve('pass_candidate').status, 'pass_candidate');
  }
});

test('material progress and priority reset low yield without losing family history', () => {
  let s = initial();
  for (let pass = 1; pass <= 5; pass++) {
    const finding = f('app:area:' + pass, { priority: pass === 3 ? 'P1' : 'P3' });
    const input = { findings: [finding], resolved: pass > 1 ? [closed('app:area:' + (pass - 1))] : [] };
    s = assess({ ...s, pass, status: 'review_ready' }, input, 'before-' + pass);
    const current = s.convergence.rounds.at(-1);
    assert.equal(current.low_yield_streak, [1, 2, 0, 0, 1][pass - 1]);
    if (pass === 3) {
      assert.equal(assessmentResult(s).status, 'reassessment_required');
      assert.throws(() => finish(s, 'ready_for_rereview', 'changed', 'r'), /Reassess/);
      assert.throws(() => assess(s, { ...input, reassessment: {} }, 'before-3'), /analysis/);
      assert.throws(() => assess(s, { ...input, findings: [], reassessment }, 'before-3'), /Preserve/);
      assert.throws(() => assess(s, { ...input, findings: [{ ...finding, action: 'defer' }], reassessment }, 'before-3'), /deferred/);
      s = assess(s, { ...input, reassessment }, 'before-3');
    }
    assert.equal(assessmentResult(s).status, 'assessment_ready');
    s = finish(s, 'ready_for_rereview', 'after-' + pass, 'r');
  }
});

test('family counts distinct passes and concentration uses the three-pass share', () => {
  let s = initial();
  for (let pass = 1; pass <= 3; pass++) {
    const findings = [f('api:contract:' + pass)];
    if (pass === 1) findings.push(f('db:mapping:1'));
    const resolved = (s.convergence?.rounds.at(-1).findings ?? []).map(old => closed(old.id));
    s = assess({ ...s, pass, status: 'review_ready' }, { findings, resolved }, 'before-' + pass);
    if (pass < 3) s = finish(s, 'ready_for_rereview', 'after-' + pass, 'r');
  }
  const { signals } = assessmentResult(s);
  assert.deepEqual(signals.find(s => s.kind === 'component_concentration'),
    { kind: 'component_concentration', component: 'api', count: 3, total: 4, passes: [1,2,3] });
  assert.deepEqual(signals.find(s => s.kind === 'recurring_family').passes, [1,2,3]);
  assert.ok(!signals.some(s => s.kind === 'diminishing_returns'));
});

test('variants count once per pass and unrelated low-impact work can pause alone', () => {
  let s = initial();
  const batches = [
    ['api:input:a', 'api:input:b'], ['db:read:a', 'db:read:b'], ['api:input:c'], ['api:input:d'],
  ];
  for (const [index, ids] of batches.entries()) {
    const pass = index + 1;
    const findings = ids.map(id => f(id, { priority: 'P3' }));
    const resolved = (s.convergence?.rounds.at(-1).findings ?? []).map(old => closed(old.id));
    const input = { findings, resolved };
    s = assess({ ...s, pass, status: 'review_ready' }, input, 'before-' + pass);
    const expected = [[], [], [{ kind: 'diminishing_returns', streak: 3 }],
      [{ kind: 'recurring_family', family: 'api:input', passes: [1, 3, 4] }]];
    assert.deepEqual(assessmentResult(s).signals ?? [], expected[index]);
    if (pass >= 3) s = assess(s, { ...input, reassessment }, 'before-' + pass);
    s = finish(s, 'ready_for_rereview', 'after-' + pass, 'r');
  }
});

test('reassessment accepts reordered JSON keys but preserves array order', () => {
  let s = round(initial(), [f('api:input:a')], 'A', 'B');
  s = assess(s, { findings: [f('api:input:b')], resolved: [closed('api:input:a')] }, 'B');
  s = finish(s, 'ready_for_rereview', 'C', 'r');
  const input = { findings: [f('api:input:c'), f('db:read')], resolved: [closed('api:input:b')] };
  s = assess({ ...s, pass: 3 }, input, 'C');
  assert.equal(assessmentResult(s).status, 'reassessment_required');
  const sorted = JSON.parse(JSON.stringify(input, (_, v) => v && typeof v === 'object' && !Array.isArray(v)
    ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a.localeCompare(b))) : v));
  assert.throws(() => assess(s, { ...input, findings: [...input.findings].reverse(), reassessment }, 'C'), /Preserve/);
  assert.equal(assessmentResult(assess(s, sorted, 'C')).status, 'reassessment_required');
  assert.equal(assessmentResult(assess(s, { ...sorted, reassessment }, 'C')).status, 'assessment_ready');
});

test('deferring a third proposal preserves the family count without reopening it', () => {
  let s = initial();
  for (let pass = 1; pass <= 4; pass++) {
    const findings = [f('api:input:' + pass)];
    if (pass === 3) findings.push(f('db:query'));
    const resolved = pass === 1 ? [] : [closed(pass === 4 ? 'db:query' : 'api:input:' + (pass - 1))];
    const input = { findings, resolved };
    const before = 'before-' + pass;
    s = assess({ ...s, pass, status: 'review_ready' }, input, before);
    if (pass === 3) {
      assert.ok(assessmentResult(s).signals.some(signal => signal.kind === 'recurring_family'));
      s = assess(s, { resolved, reassessment,
        findings: [{ ...findings[0], action: 'defer' }, findings[1]] }, before);
    }
    assert.equal(assessmentResult(s).status, 'assessment_ready');
    s = finish(s, 'ready_for_rereview', 'after-' + pass, 'r');
  }
});

test('one issue may progress beyond four passes by fixing distinct retained failing cases', () => {
  let s = initial();
  for (let pass = 1; pass <= 6; pass++) {
    const checks = Array.from({ length: 6 }, (_, i) => check(`case-${i + 1}`, i < pass - 1 ? 'pass' : 'fail'));
    s = assess({ ...s, pass, status: 'review_ready' }, { findings: [f('core', { checks })] }, `before-${pass}`);
    if (pass % 3 === 0) {
      assert.equal(assessmentResult(s).status, 'reassessment_required');
      assert.equal(s.convergence.rounds.at(-1).low_yield_streak, 0);
      s = assess(s, { findings: [f('core', { checks })], reassessment }, `before-${pass}`);
    }
    assert.equal(s.status, 'review_ready');
    assert.equal(s.convergence.rounds.at(-1).issue_progress[0].stalled_attempts, 0);
    s = finish(s, 'ready_for_rereview', `after-${pass}`, `resolution-${pass}`);
  }
  s = assess({ ...s, pass: 7, status: 'review_ready' }, { findings: [], resolved: [closed('core', Array.from({ length: 6 }, (_, i) => check(`case-${i + 1}`, 'pass')))] }, 'after-6');
  assert.doesNotThrow(() => finish(s, 'pass_candidate', 'after-6', 'resolution-7'));
});
test('reviewer silence cannot close an issue without passing regression evidence', () => {
  const s = round(initial(), [f('core')], 'A', 'B');
  assert.throws(() => assess(s, { findings: [] }, 'B'), /Recheck outstanding issue core/);
  assert.throws(() => assess(s, { findings: [], resolved: [closed('core', [])] }, 'B'), /nonempty array/);
  assert.throws(() => assess(s, { findings: [], resolved: [closed('core', [check('repro')])] }, 'B'), /still has a failing check/);
  assert.throws(() => assess(s, { findings: [], resolved: [closed('other')] }, 'B'), /outstanding fix/);
  const verified = assess(s, { findings: [], resolved: [closed('core')] }, 'B');
  assert.deepEqual(verified.convergence.rounds.at(-1).retired_ids, ['core']);
});
test('renaming or dropping a check cannot manufacture progress', () => {
  const s = round(initial(), [f('core')], 'A', 'B');
  assert.throws(() => assess(s, { findings: [f('core', { new_evidence: 'New claim', checks: [check('renamed')] })] }, 'B'), /Retain and recheck core\/repro/);
  assert.throws(() => assess(s, { findings: [], resolved: [closed('core', [check('other', 'pass')])] }, 'B'), /Retain and recheck core\/repro/);
  assert.throws(() => assess(initial(), { findings: [f('core', { checks: [check('a'), check('a')] })] }, 'A'), /duplicate check/);
  assert.throws(() => assess(initial(), { findings: [f('core', { checks: [check('a', 'pass')] })] }, 'A'), /failing check/);
});
test('a check regression stops even alongside verified improvements and new evidence', () => {
  const s = round(initial(), [f('core', { checks: [check('a', 'pass'), check('b')] })], 'A', 'B');
  const stopped = assess(s, { findings: [f('core', { new_evidence: 'Changed implementation', checks: [check('a'), check('b', 'pass')] })] }, 'B');
  assert.equal(stopped.status, 'convergence_blocked');
  assert.match(stopped.convergence.stop.reason, /passing issue check/);
  assert.deepEqual(stopped.convergence.stop.evidence[0].regressed_checks, ['a']);
});
test('older v2 history remains readable and gains per-issue checks on the next assessment', () => {
  const oldFinding = f('core'); delete oldFinding.checks;
  const s = { status: 'review_ready', pass: 2, report: 'pass-2', convergence: { version: 1, decisions: [], rounds: [
    { pass: 1, before: 'A', after: 'B', findings: [oldFinding], status: 'ready_for_rereview', retired_ids: [] },
  ] } };
  const next = assess(s, { findings: [f('core', { new_evidence: 'Current repro establishes the check baseline' })] }, 'B');
  assert.equal(next.convergence.rounds.at(-1).issue_progress[0].stalled_attempts, 1);
  const fixed = finish(next, 'ready_for_rereview', 'C', 'resolution-2');
  const stopped = assess({ ...fixed, pass: 3, status: 'review_ready' }, { findings: [f('core', { new_evidence: 'Another claim' })] }, 'C');
  assert.equal(stopped.status, 'convergence_blocked');
  assert.deepEqual(stopped.convergence.rounds[0], s.convergence.rounds[0]);
});
test('blocked issues remain outstanding until verified or explicitly dispositioned', () => {
  let s = round(initial(), [f('core', { priority: 'P1' })], 'A', 'B');
  s = assess(s, { findings: [f('core', { priority: 'P1', action: 'blocked' })] }, 'B');
  s = finish(s, 'blocked', 'B', 'resolution-2');
  s = { ...s, pass: 3, status: 'review_ready' };
  assert.throws(() => assess(s, { findings: [] }, 'C'), /Recheck outstanding issue core/);
  const verified = assess(s, { findings: [], resolved: [closed('core')] }, 'C');
  assert.doesNotThrow(() => finish(verified, 'pass_candidate', 'C', 'resolution-3'));
});
test('an outstanding P0 cannot become P1 even on an evidenced retry', () => {
  const s = round(initial(), [f('critical', { priority: 'P0' })], 'A', 'B');
  const retry = priority => assess(s, {
    findings: [f('critical', { priority, new_evidence: 'Another affected caller.' })],
  }, 'B');
  assert.throws(() => retry('P1'), /downgraded/);
  assert.equal(retry('P0').status, 'review_ready');
});

test('resume resets counters but preserves all outstanding issues and their retained checks', t => {
  let s = round(initial(), [f('core', { priority: 'P1' })], 'A', 'B');
  s = assess(s, { findings: [f('core', { priority: 'P1' }), f('new-at-stop', { priority: 'P1' })] }, 'B');
  assert.equal(s.status, 'convergence_blocked');
  const folder = mkdtempSync(join(canonicalTmpdir, 'review-loop-decision-'));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  const decision = join(folder, 'decision.md');
  writeFileSync(decision, 'User authorized a revised attempt, preserving mandatory fixes.');
  s = { ...resume(s, decision), pass: 3, status: 'review_ready' };
  assert.throws(() => assess(s, { findings: [] }, 'C'), /Recheck outstanding issue/);
  assert.throws(() => assess(s, { findings: [f('core'), f('new-at-stop')] }, 'C'), /downgraded/);
  const mandatory = id => f(id, { priority: 'P1' });
  assert.throws(() => assess(s, { findings: [{ ...mandatory('core'), checks: [check('renamed')] }, mandatory('new-at-stop')] }, 'C'), /Retain and recheck/);
  const retried = assess(s, { findings: [mandatory('core'), mandatory('new-at-stop')] }, 'C');
  assert.equal(retried.status, 'review_ready');
  assert.equal(retried.convergence.rounds.at(-1).issue_progress[0].stalled_attempts, 0);
  const verified = assess(s, { findings: [], resolved: [closed('core'), closed('new-at-stop')] }, 'D');
  assert.doesNotThrow(() => finish(verified, 'pass_candidate', 'D', 'resolution-3'));
});
test('stable invalid and eligible deferred findings permit completion', () => {
  let s = initial();
  s = assess(s, { findings: [f('noise', { action: 'invalid' })] }, 'A');
  s = finish(s, 'pass_candidate', 'A', 'r1');
  s = assess({ ...s, status: 'review_ready', pass: 3 }, { findings: [f('noise', { action: 'invalid' }), f('polish', { action: 'defer' })] }, 'A');
  assert.doesNotThrow(() => finish(s, 'pass_candidate', 'A', 'r3'));
  assert.throws(() => assess(initial(), { findings: [f('p1', { action: 'defer', priority: 'P1' })] }, 'A'), /deferred/);
});
test('same content and unassessed or actionable completion cannot bypass guards', () => {
  assert.throws(() => finish(initial(), 'pass_candidate', 'A', 'r'), /Assess/);
  let s = assess(initial(), { findings: [f('x')] }, 'A');
  assert.throws(() => finish(s, 'ready_for_rereview', 'A', 'r'), /changed content/);
  assert.throws(() => finish(s, 'pass_candidate', 'A', 'r'), /required fix/);
  assert.equal(assess(initial(), { findings: [], stop_reason: 'Semantic oscillation', stop_evidence: 'Pass 1 and 3 restore the same contract' }, 'A').status, 'convergence_blocked');
});

const podman = process.platform === 'linux' && process.env.REVIEW_LOOP_LINUX === 'podman-text-snapshot';
const isolationSkip = process.platform === 'darwin' || podman ? false : 'requires isolated reviewer';

function fixture(t) {
  // Never inherit a caller's Git worktree, index, config overrides or hooks.
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith('GIT_')));
  env.GIT_CONFIG_GLOBAL = '/dev/null';
  env.GIT_CONFIG_NOSYSTEM = '1';
  const root = mkdtempSync(join(canonicalTmpdir, 'review-loop-v2-test-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const exec = (cmd, args) => {
    const r = spawnSync(cmd, args, { cwd: root, env, encoding: 'utf8' });
    assert.equal(r.status, 0, `${cmd} ${args.join(' ')}: ${r.stderr}`);
    return r.stdout;
  };
  exec('git', ['init', '-b', 'main']);
  exec('git', ['config', 'user.name', 'Review fixture']);
  exec('git', ['config', 'user.email', 'fixture@example.test']);
  exec('git', ['config', 'commit.gpgsign', 'false']);
  writeFileSync(join(root, 'app.txt'), 'base\n');
  exec('git', ['add', 'app.txt']);
  exec('git', ['commit', '-m', 'fixture']);
  exec('git', ['switch', '-c', 'feature']);
  writeFileSync(join(root, 'app.txt'), 'A\n');
  const loop = join(root, '.review-loop-v2');
  mkdirSync(loop);
  // Keep the fake executable outside the reviewed repository.
  const fakeDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-v2-codex-'));
  t.after(() => rmSync(fakeDir, { recursive: true, force: true }));
  const fake = join(fakeDir, 'codex');
  writeFileSync(fake, '#!/usr/bin/env node\nif (process.argv.includes("--sandbox") && process.argv.slice(2, 7).join(" ") !== "--sandbox read-only --ask-for-approval on-request review") throw Error("bad global review flags");\nconsole.log(process.argv.includes("login") ? "Logged in using ChatGPT" : "[P2] Fixture finding at app.txt:1");\n', { mode: 0o755 });
  const accounts = join(fakeDir, 'accounts');
  const personal = join(accounts, 'personal'); mkdirSync(personal, { recursive: true });
  const token = 'fixture.' + Buffer.from(JSON.stringify({ sub: 'fixture-user' })).toString('base64url') + '.unsigned';
  writeFileSync(join(personal, 'auth.json'), JSON.stringify({ tokens: { account_id: 'fixture-workspace', id_token: token } }));
  function call(args, ok = true) {
    const invoke = approval => spawnSync(process.execPath, [helper, ...args, ...(!isCodex ? ['--account', 'personal'] : [])], { cwd: root, encoding: 'utf8', env: { ...env, REVIEW_LOOP_SEND_FULL_TEXT: approval, REVIEW_LOOP_CODEX_BIN: fake, REVIEW_LOOP_ACCOUNTS_DIR: accounts } });
    let r = invoke(undefined);
    // Synthetic fixtures and fake executable only. Never inherit real consent.
    const approval = r.stderr?.match(/REVIEW_LOOP_SEND_FULL_TEXT=([a-f0-9]{64})/);
    if (podman && approval && ok) {
      assert.equal(r.status, 6);
      const stale = invoke(undefined);
      assert.equal(stale.status, 6);
      const replay = invoke(approval[1]);
      assert.equal(replay.status, 6);
      const fresh = replay.stderr.match(/REVIEW_LOOP_SEND_FULL_TEXT=([a-f0-9]{64})/);
      assert.notEqual(fresh[1], approval[1]);
      r = invoke(fresh[1]);
    }
    if (!ok) { assert.notEqual(r.status, 0, r.stdout); return r; }
    assert.equal(r.status, 0, r.stderr);
    const line = r.stdout.split('\n').findLast(l => /^REVIEW_LOOP_(STATE|RESULT) /.test(l));
    assert.ok(line, r.stdout);
    return JSON.parse(line.slice(line.indexOf(' ') + 1));
  }
  let currentPass;
  function review(extra = []) {
    let r = call(isCodex ? ['prepare', ...extra] : extra);
    currentPass = r.pass;
    if (isCodex && r.status === 'prepared') {
      writeFileSync(join(loop, 'raw.md'), '[P2] Fixture finding at app.txt:1');
      r = call(['record-review', '--pass', String(r.pass), '--input', '.review-loop-v2/raw.md']);
    }
    return r;
  }
  function assessment(findings, extra = {}, feedbackFile = null) {
    const state = JSON.parse(readFileSync(join(loop, 'state.json')));
    const previous = state.convergence?.rounds.findLast(r => r.pass < currentPass);
    const resolved = (previous?.findings ?? []).filter(old => old.action === 'fix' && !findings.some(f => f.id === old.id)).map(old => closed(old.id, old.checks.map(c => ({ ...c, result: 'pass' }))));
    writeFileSync(join(loop, 'assessment.json'), JSON.stringify({ findings, resolved, ...extra }));
    const feedbackArgs = feedbackFile ? ['--feedback-file', feedbackFile] : [];
    return call(isCodex
      ? ['assess', '--pass', String(currentPass), '--input', '.review-loop-v2/assessment.json', ...feedbackArgs]
      : ['--assess', '.review-loop-v2/assessment.json', ...feedbackArgs]);
  }
  function resolve(status, content) {
    if (content) writeFileSync(join(root, 'app.txt'), content+'\n');
    const resolution = `.review-loop-v2/pass-${currentPass}-resolution.md`;
    writeFileSync(join(root, resolution), `Evidence and verification.\n${status.toUpperCase()}\n`);
    return call(isCodex ? ['resolve', '--pass', String(currentPass), '--status', status, '--resolution', resolution] : ['--resolve', resolution, '--status', status]);
  }
  return { root, loop, fake, env, call, review, assessment, resolve, exec };
}

test('productive work continues past five by default and still requires confirmation', t => {
  const h = fixture(t);
  for (let p = 1; p <= 6; p++) {
    assert.equal(h.review().pass, p);
    assert.equal(JSON.parse(readFileSync(join(h.loop, 'state.json'))).pass_budget, null);
    assert.equal(h.assessment([f(`defect-${p}`)]).status, 'assessment_ready');
    assert.equal(h.resolve('ready_for_rereview', `fix-${p}`).status, 'ready_for_rereview');
  }
  assert.equal(h.review().pass, 7);
  h.assessment([]);
  assert.equal(h.resolve('pass_candidate').status, 'pass_candidate');
  assert.equal(h.call(isCodex ? ['complete'] : ['--mark-complete']).status, 'complete');
  assert.ok(existsSync(join(h.loop, 'checkpoint.json')));
});
test('per-issue stalls persist through the real helper despite unrelated fixes', t => {
  const h = fixture(t);
  for (let pass = 1; pass <= 3; pass++) {
    assert.equal(h.review().pass, pass);
    const result = h.assessment([
      f('core', { new_evidence: `Reproduced extra case ${pass}` }),
      f(`minor-${pass}`),
    ]);
    if (pass < 3) {
      assert.equal(result.status, 'assessment_ready');
      assert.equal(h.resolve('ready_for_rereview', `attempt-${pass}`).status, 'ready_for_rereview');
    } else {
      assert.equal(result.status, 'convergence_blocked');
      assert.equal(result.evidence[0].id, 'core');
      assert.equal(result.evidence[0].stalled_attempts, 2);
    }
  }
  const before = readFileSync(join(h.root, 'app.txt'), 'utf8');
  assert.equal(h.review().status, 'convergence_blocked');
  if (isCodex) h.call(['complete'], false);
  else assert.equal(h.call(['--mark-complete']).status, 'convergence_blocked');
  assert.equal(readFileSync(join(h.root, 'app.txt'), 'utf8'), before);
  assert.equal(existsSync(join(h.loop, 'checkpoint.json')), false);
  const state = JSON.parse(readFileSync(join(h.loop, 'state.json')));
  assert.deepEqual(state.convergence.rounds[2].retired_ids, ['minor-2']);
  assert.deepEqual(state.convergence.stop.evidence[0].attempt_passes, [1, 2, 3]);
});
test('A to B to A stops durably, cannot complete, and explicit decision permits next review', t => {
  const h = fixture(t);
  h.review(); h.assessment([f('one')]); h.resolve('ready_for_rereview', 'B');
  h.review(); h.assessment([f('two')]);
  const stopped = h.resolve('ready_for_rereview', 'A');
  assert.equal(stopped.status, 'convergence_blocked');
  assert.equal(h.review().status, 'convergence_blocked');
  writeFileSync(join(h.root, 'app.txt'), 'incidental edit\n');
  assert.equal(h.review().status, 'convergence_blocked');
  if (isCodex) h.call(['complete'], false);
  else assert.equal(h.call(['--mark-complete']).status, 'convergence_blocked');
  assert.equal(existsSync(join(h.loop, 'checkpoint.json')), false);
  writeFileSync(join(h.loop, 'decision.md'), 'User chose the revised contract and authorized one new attempt.');
  assert.equal(h.call(isCodex ? ['resume', '--decision', '.review-loop-v2/decision.md'] : ['--resume', '.review-loop-v2/decision.md']).status, 'ready_for_rereview');
  assert.equal(h.review().pass, 3);
  const state = JSON.parse(readFileSync(join(h.loop, 'state.json')));
  assert.equal(state.convergence.decisions.length, 1);
  assert.equal(state.convergence.rounds.length, 2);
  h.assessment([f('three')]); h.resolve('ready_for_rereview', 'next');
  h.review();
  assert.equal(h.assessment([f('three')]).status, 'convergence_blocked');
});
test('only an explicit unlimited request clears a stored limit and retains history', t => {
  const h = fixture(t);
  h.review(['--max-passes', '1']);
  h.assessment([f('one')]);
  h.resolve('ready_for_rereview', 'B');
  const stop = h.review();
  assert.equal(stop.status, 'max_passes_reached');
  assert.equal(stop.branch_ready, false);
  assert.equal(existsSync(join(h.loop, 'checkpoint.json')), false);
  assert.equal(h.review(['--max-passes', 'unlimited']).pass, 2);
  h.assessment([f('two')]);
  h.resolve('ready_for_rereview', 'C');
  assert.equal(h.review().pass, 3);
  const state = JSON.parse(readFileSync(join(h.loop, 'state.json')));
  assert.equal(state.pass_budget, null);
  assert.equal(state.convergence.rounds.length, 2);
});
test('user budget is enforced and can be explicitly raised', t => {
  const h = fixture(t);
  h.review(['--max-passes', '1']); h.assessment([f('one')]); h.resolve('ready_for_rereview', 'B');
  assert.equal(h.review().status, 'max_passes_reached');
  assert.equal(h.review(['--max-passes', '2']).pass, 2);
});
test('staging does not count as substantive progress', t => {
  const h = fixture(t);
  h.review(); h.assessment([f('one')]); h.exec('git', ['add', 'app.txt']);
  const resolution = '.review-loop-v2/staged-resolution.md';
  writeFileSync(join(h.root, resolution), 'READY_FOR_REREVIEW\n');
  h.call(isCodex ? ['resolve', '--pass', '1', '--status', 'ready_for_rereview', '--resolution', resolution] : ['--resolve', resolution, '--status', 'ready_for_rereview'], false);
});
test('v1 artifacts are untouched and excluded from the review target', t => {
  const h = fixture(t);
  const old = join(h.root, '.review-loop'); mkdirSync(old);
  writeFileSync(join(old, 'state.json'), '{"status":"complete","pass":4}');
  h.review();
  writeFileSync(join(old, 'other-report.md'), 'Original reviewer history');
  assert.equal(h.assessment([]).status, 'assessment_ready');
  assert.equal(readFileSync(join(old, 'state.json'), 'utf8'), '{"status":"complete","pass":4}');
  assert.equal(h.resolve('pass_candidate').status, 'pass_candidate');
});

test('an imported report is used only once, then requests a fresh review', { skip: !isCodex }, t => {
  const h = fixture(t);
  const input = join(h.loop, 'imported.md'); writeFileSync(input, '[P1] Existing review');
  assert.equal(h.review(['--initial-report', input]).imported, true);
  h.assessment([f('imported')]); h.resolve('ready_for_rereview', 'B');
  const next = h.call(['prepare', '--initial-report', input]);
  assert.equal(next.status, 'prepared'); assert.equal(next.pass, 2);
});

test('Claude records supplied-feedback identity only after its fresh Codex pass', { skip: isCodex }, t => {
  const h = fixture(t);
  const feedbackDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-feedback-'));
  t.after(() => rmSync(feedbackDir, { recursive: true, force: true }));
  const feedback = join(feedbackDir, 'report.md');
  const bytes = Buffer.from('[P1] caller-only supplied finding\n');
  writeFileSync(feedback, bytes);

  if (isolationSkip) {
    const marker = join(h.root, 'reviewer-started');
    writeFileSync(h.fake, `#!/usr/bin/env node\nrequire('node:fs').writeFileSync(${JSON.stringify(marker)}, 'started');\n`);
    const refusal = h.call(['--feedback-file', feedback], false);
    assert.equal(refusal.status, 6);
    assert.match(refusal.stderr, /requires macOS sandbox-exec/);
    assert.equal(existsSync(marker), false);
    assert.equal(existsSync(join(h.loop, 'pass-01-codex.md')), false);
    assert.equal(existsSync(join(h.loop, 'state.json')), false);
    return;
  }
  const result = h.call(['--feedback-file', feedback]);
  assert.equal(result.status, 'review_ready');
  assert.equal(result.supplied_feedback.phase, 'bound_after_independent_review');
  assert.equal(result.supplied_feedback.bytes, bytes.length);
  const state = readFileSync(join(h.loop, 'state.json'), 'utf8');
  assert.match(state, /bound_after_independent_review/);
  assert.doesNotMatch(state, /caller-only supplied finding/);
});

test('supplied feedback stays bound and isolated through a confirmation pass', { skip: isCodex || isolationSkip }, t => {
  const h = fixture(t);
  const feedbackDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-feedback-'));
  t.after(() => rmSync(feedbackDir, { recursive: true, force: true }));
  const feedback = join(feedbackDir, 'report.md');
  writeFileSync(feedback, '[P1] caller-only finding');
  let state = h.call(['--feedback-file', feedback]);
  assert.equal(state.status, 'review_ready');
  h.assessment([], {}, feedback);
  h.resolve('ready_for_rereview', 'fixed');
  state = h.call(['--feedback-file', feedback]);
  assert.equal(state.pass, 2);
  assert.equal(state.status, 'review_ready');
  const persisted = JSON.parse(readFileSync(join(h.loop, 'state.json')));
  assert.equal(persisted.feedback_provenance.sha256.length, 64);
  assert.equal(persisted.supplied_feedback, null);
});

test('symlinked feedback parents are rejected before state or report creation', t => {
  const h = fixture(t);
  const feedbackDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-feedback-'));
  const symlinkParent = join(canonicalTmpdir, `review-loop-feedback-link-${process.pid}-${Date.now()}`);
  t.after(() => rmSync(feedbackDir, { recursive: true, force: true }));
  t.after(() => rmSync(symlinkParent, { recursive: true, force: true }));
  writeFileSync(join(feedbackDir, 'report.md'), '[P1] symlinked parent');
  symlinkSync(feedbackDir, symlinkParent, 'dir');
  const feedback = join(symlinkParent, 'report.md');

  const failed = h.call(isCodex
    ? ['prepare', '--feedback-file', feedback]
    : ['--feedback-file', feedback], false);
  assert.match(failed.stderr, /symbolic link/i);
  assert.doesNotMatch(failed.stderr, new RegExp(symlinkParent.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
  assert.doesNotMatch(failed.stderr, new RegExp(feedbackDir.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
  assert.equal(existsSync(join(h.loop, 'state.json')), false);
  assert.equal(existsSync(join(h.loop, 'pass-01-codex.md')), false);
});

test('Claude rejects supplied feedback inside the reviewer repository', { skip: isCodex }, t => {
  const h = fixture(t);
  const feedback = join(h.root, 'private-review.md');
  writeFileSync(feedback, '[P1] private feedback');
  const failed = h.call(['--feedback-file', feedback], false);
  assert.match(failed.stderr, /outside the repository/i);
});

test('Claude requires unchanged supplied feedback before reusing or assessing its pass', { skip: isCodex || isolationSkip }, t => {
  const h = fixture(t);
  const feedbackDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-feedback-'));
  t.after(() => rmSync(feedbackDir, { recursive: true, force: true }));
  const feedback = join(feedbackDir, 'report.md');
  writeFileSync(feedback, 'first bytes');
  h.call(['--feedback-file', feedback]);
  assert.match(h.call([], false).stderr, /same supplied feedback/i);
  writeFileSync(feedback, 'changed bytes');
  assert.match(h.call(['--feedback-file', feedback], false).stderr, /sealed identity changed/i);
});

test('Claude feedback-mode reviewer is sandbox-denied from the external feedback directory', { skip: isCodex || isolationSkip }, t => {
  const h = fixture(t);
  const feedbackDir = mkdtempSync(join(canonicalTmpdir, 'review-loop-feedback-'));
  t.after(() => rmSync(feedbackDir, { recursive: true, force: true }));
  const feedback = join(feedbackDir, 'report.md');
  writeFileSync(feedback, 'DO_NOT_LEAK');
  writeFileSync(h.fake, `#!/usr/bin/env node\nconst fs = require('node:fs');\nif (process.argv.includes('login')) console.log('Logged in using ChatGPT'); else { try { console.log(fs.readFileSync(${JSON.stringify(feedback)}, 'utf8')); } catch { console.log('[P2] sandbox denied external feedback'); } }\n`, { mode: 0o755 });

  const result = h.call(['--feedback-file', feedback]);
  assert.equal(result.status, 'review_ready');
  const report = readFileSync(join(h.root, result.report), 'utf8');
  assert.match(report, /sandbox denied external feedback/);
  assert.doesNotMatch(report, /DO_NOT_LEAK/);
});

test('staging a previously untracked file is not progress', t => {
  const h = fixture(t);
  writeFileSync(join(h.root, 'new.txt'), 'unchanged content');
  h.review(); h.assessment([f('one')]); h.exec('git', ['add', 'new.txt']);
  const resolution = '.review-loop-v2/staged-resolution.md';
  writeFileSync(join(h.root, resolution), 'READY_FOR_REREVIEW\n');
  h.call(isCodex ? ['resolve', '--pass', '1', '--status', 'ready_for_rereview', '--resolution', resolution] : ['--resolve', resolution, '--status', 'ready_for_rereview'], false);
});

test('offline mock reviewer exposes unchanged helper lifecycle branches', { skip: isCodex }, t => {
  const h = fixture(t);
  const first = h.review();
  assert.equal(first.status, 'review_ready');
  assert.equal(first.pass, 1);
  assert.equal(h.review().reused, true);

  assert.equal(h.assessment([]).status, 'assessment_ready');
  assert.equal(h.resolve('pass_candidate').status, 'pass_candidate');
  assert.equal(h.call(['--mark-complete']).status, 'complete');
  assert.equal(h.review().status, 'already_complete');

  writeFileSync(join(h.root, 'app.txt'), 'new reviewed change\n');
  const fresh = h.review();
  assert.equal(fresh.status, 'review_ready');
  assert.equal(fresh.reused, false);
  assert.equal(fresh.pass, 1);
  const archives = readdirSync(join(h.loop, 'archive'));
  assert.equal(archives.length, 1);
  assert.ok(existsSync(join(h.loop, 'archive', archives[0], 'pass-01-codex.md')));
});

test('offline mock reviewer error leaves a pending feedback file untouched', { skip: isCodex }, t => {
  const h = fixture(t);
  const pending = join(h.loop, 'pending-feedback.md');
  const bytes = Buffer.from('supplied:R-17\noriginal bytes\n');
  writeFileSync(pending, bytes);
  writeFileSync(h.fake, '#!/usr/bin/env node\nif (process.argv.includes("login")) console.log("Logged in using ChatGPT"); else { console.error("offline reviewer interruption"); process.exit(75); }\n', { mode: 0o755 });

  const failed = h.call([], false);
  assert.match(failed.stderr, /Codex review failed/);
  assert.deepEqual(readFileSync(pending), bytes);
  assert.equal(existsSync(join(h.loop, 'archive')), false);
});

test('failed dispatch preserves both initial limits and extensions without spending a pass', t => {
  const h = fixture(t);
  const working = readFileSync(h.fake);
  function interrupt(limit) {
    writeFileSync(h.fake, '#!/usr/bin/env node\nif (process.argv.includes("login")) console.log("Logged in using ChatGPT"); else process.exit(75);\n');
    assert.match(h.call(['--max-passes', limit], false).stderr, /Codex review failed/);
    writeFileSync(h.fake, working);
  }
  interrupt('1');
  assert.equal(h.review().pass, 1);
  h.assessment([f('first')]);
  h.resolve('ready_for_rereview', 'fix');
  assert.equal(h.review().status, 'max_passes_reached');
  interrupt('2');
  assert.equal(h.review().pass, 2);
  assert.equal(JSON.parse(readFileSync(join(h.loop, 'state.json'))).pass_budget, 2);
});

test('failed login preserves an explicit one-pass limit on retry', t => {
  const h = fixture(t);
  const working = readFileSync(h.fake);
  writeFileSync(h.fake, '#!/usr/bin/env node\nprocess.exit(1);\n');
  assert.match(h.call(['--max-passes', '1'], false).stderr, /login is unavailable/);
  writeFileSync(h.fake, working);
  assert.equal(h.review().pass, 1);
  h.assessment([f('first')]);
  h.resolve('ready_for_rereview', 'fix');
  assert.equal(h.review().status, 'max_passes_reached');
});

test('lowering a budget stops subsequent flagless attempts until cleared', t => {
  const h = fixture(t);
  h.review();
  h.assessment([f('one')]);
  h.resolve('ready_for_rereview', 'B');
  if (!isCodex) {
    assert.equal(h.call(['--dry-run', '--max-passes', '1']).status, 'max_passes_reached');
    assert.equal(JSON.parse(readFileSync(join(h.loop, 'state.json'))).pass_budget, null);
  }
  assert.equal(h.review(['--max-passes', '1']).status, 'max_passes_reached');
  assert.equal(h.review().status, 'max_passes_reached');
  assert.equal(h.review(['--max-passes', 'unlimited']).pass, 2);
});

test('reusing a report can set and clear a limit without spending another pass', t => {
  const h = fixture(t);
  h.review();
  const saved = () => JSON.parse(readFileSync(join(h.loop, 'state.json')));
  const reuse = (...args) => h.call([...(isCodex ? ['prepare'] : []), ...args]);
  assert.equal(reuse('--max-passes', '1').reused, true);
  assert.equal(saved().pass_budget, 1);
  reuse('--dry-run', '--max-passes', 'unlimited');
  assert.equal(saved().pass_budget, 1);
  assert.equal(reuse('--max-passes', 'unlimited').reused, true);
  assert.equal(saved().pass_budget, null);
  h.assessment([f('one')]);
  h.resolve('ready_for_rereview', 'B');
  assert.equal(h.review().pass, 2);
});

test('Podman supplies the patch but no writable source or private history', { skip: !podman }, t => {
  const h = fixture(t);
  const notes = mkdtempSync(join(canonicalTmpdir, 'review-notes-'));
  t.after(() => rmSync(notes, { recursive: true, force: true }));
  const file = join(notes, 'feedback');
  writeFileSync(file, 'PRIVATE_SENTINEL');
  h.env.GIT_CONFIG_GLOBAL = join(notes, 'gitconfig');
  writeFileSync(h.env.GIT_CONFIG_GLOBAL, '[core]\n excludesFile = "' + join(notes, 'ignore') + '"\n');
  writeFileSync(join(notes, 'ignore'), '.env-test\n');
  writeFileSync(join(h.root, '.env-test'), 'PRIVATE_SENTINEL');
  writeFileSync(join(h.root, 'ordinary.txt'), 'GIT binary patch\n');

  mkdirSync(join(h.root, '.review-loop'));
  writeFileSync(join(h.root, '.review-loop', 'legacy'), 'PRIVATE_SENTINEL');
  writeFileSync(join(h.loop, 'previous'), 'PRIVATE_SENTINEL');
  writeFileSync(join(h.root, 'app.txt'), 'committed-layer');
  h.exec('git', ['commit', '-am', 'committed']);
  writeFileSync(join(h.root, 'app.txt'), 'A');
  h.exec('git', ['add', 'app.txt']);
  writeFileSync(join(h.root, 'app.txt'), 'unstaged\n');
  writeFileSync(join(h.root, 'extra.txt'), 'untracked\n');
  writeFileSync(h.fake, `#!/usr/bin/env node
if (process.argv.includes('login')) { console.log('Logged in using ChatGPT'); process.exit(0); }
const fs = require('node:fs');
const assert = require('node:assert/strict');
const input = fs.readFileSync(0, 'utf8');
for (const line of ['+committed-layer', '-committed-layer', '+A', '+unstaged', '+untracked']) assert(input.includes(line));
assert(!input.includes('PRIVATE_SENTINEL'));
assert.equal(fs.readFileSync('app.txt', 'utf8').trim(), 'unstaged');
for (const p of ['.review-loop', '.review-loop-v2', ${JSON.stringify(file)}, ${JSON.stringify(h.root)}]) assert(!fs.existsSync(p));
assert.throws(() => fs.writeFileSync('app.txt', 'bad'));
assert.throws(() => fs.chmodSync('app.txt', 0o777));
require('node:child_process').execFileSync('/bin/sh', ['-ec', 'test ! -e .review-loop-v2 && test ! -w app.txt']);
console.log('[P2] Fixture finding at app.txt:1');
`);
  const args = ['--feedback-file', file];
  if (isCodex) h.call(['prepare', ...args]);
  const dispatch = isCodex ? ['dispatch-review', '--pass', '1', ...args] : args;
  const blocked = h.call(dispatch, false);
  assert.equal(blocked.status, 6);
  assert.match(blocked.stderr, /Approval required: send all tracked text/);
  const result = h.call(dispatch);
  assert.equal(result.status, 'review_ready');
  assert.equal(readFileSync(join(h.root, 'app.txt'), 'utf8'), 'unstaged\n');
});
