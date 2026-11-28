// Reviewer settings provenance, failure handling, and audited transitions.
// These tests run the real runner against an isolated fake Codex CLI. They do
// not contact a model provider; live model verification is a separate check.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { prepareAccountHome, resolveReviewerSettings, observedReviewerSettings, providerFailure, SOURCES } from './review-accounts.mjs';

const runner = join(dirname(fileURLToPath(import.meta.url)), 'run-review-pass.mjs');
const FIX = { id: 'app:value', priority: 'P2', action: 'fix', evidence: 'app.txt holds the wrong value.', checks: [{ id: 'value-correct', result: 'fail', evidence: 'cat app.txt: expected fixed, observed proposal' }] };

function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), 'review-settings-tests-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const main = join(root, 'main'); mkdirSync(main);
  writeFileSync(join(main, 'config.toml'), '# MAIN_CONFIG_SENTINEL');
  const env = { ...process.env, CODEX_HOME: main, REVIEW_LOOP_ACCOUNTS_DIR: join(root, 'accounts'), REVIEW_LOOP_CONFIG: join(root, 'settings.json') };
  for (const name of ['REVIEW_LOOP_ACCOUNT', 'REVIEW_LOOP_MODEL', 'REVIEW_LOOP_REASONING_EFFORT', 'FAKE_REJECT', 'FAKE_REPORT_MODEL', 'FAKE_REPORT_EFFORT', 'FAKE_NO_HEADER', 'FAKE_REVIEW_TEXT']) delete env[name];
  const repo = join(root, 'repo'); mkdirSync(repo);
  const git = args => { const r = spawnSync('git', args, { cwd: repo, encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr); return r.stdout; };
  git(['init', '-b', 'main']);
  writeFileSync(join(repo, 'app.txt'), 'baseline\n');
  git(['add', '.']); git(['-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'Baseline']);
  writeFileSync(join(repo, 'app.txt'), 'proposal\n');
  const fake = join(root, 'codex'); const calls = join(root, 'calls.jsonl');
  writeFileSync(fake, `#!/usr/bin/env node
import fs from 'node:fs';
const args = process.argv.slice(2);
fs.appendFileSync(${JSON.stringify(calls)}, JSON.stringify({ args, home: process.env.CODEX_HOME }) + '\\n');
if (args.includes('login')) { console.log('Logged in using ChatGPT'); process.exit(0); }
const setting = key => { const entry = args.find(a => a.startsWith(key + '=')); return entry ? JSON.parse(entry.slice(key.length + 1)) : null; };
const model = process.env.FAKE_REPORT_MODEL ?? setting('model') ?? 'provider-chosen-model';
const effort = process.env.FAKE_REPORT_EFFORT ?? setting('model_reasoning_effort') ?? 'medium';
if (!process.env.FAKE_NO_HEADER) console.error('--------\\nmodel: ' + model + '\\nprovider: openai\\nreasoning effort: ' + effort + '\\n--------');
if (process.env.FAKE_REJECT === model) {
  console.error('ERROR: ' + JSON.stringify({ type: 'error', status: 400, error: { type: 'invalid_request_error', message: "The '" + model + "' model is not supported.", code: 'model_not_found' } }));
  process.exit(1);
}
console.log(process.env.FAKE_REVIEW_TEXT ?? 'No findings.');
`, { mode: 0o755 });
  const baseEnv = { ...env, REVIEW_LOOP_CODEX_BIN: fake };
  const loop = join(repo, '.review-loop-v2');
  function run(args, extraEnv = {}) {
    return spawnSync(process.execPath, [runner, '--base', 'main', ...args], { cwd: repo, env: { ...baseEnv, ...extraEnv }, encoding: 'utf8' });
  }
  function call(args = [], extraEnv = {}) {
    const p = run(args, extraEnv);
    assert.equal(p.status, 0, p.stderr);
    return JSON.parse(p.stdout.split('\n').findLast(l => l.startsWith('REVIEW_LOOP_RESULT ')).slice(19));
  }
  function refuse(args = [], pattern, extraEnv = {}) {
    const p = run(args, extraEnv);
    assert.notEqual(p.status, 0, p.stdout);
    if (pattern) assert.match(p.stderr, pattern);
    return p;
  }
  const write = (name, text) => { writeFileSync(join(loop, name), text); return `.review-loop-v2/${name}`; };
  const state = () => JSON.parse(readFileSync(join(loop, 'state.json'), 'utf8'));
  const reviews = () => existsSync(calls) ? readFileSync(calls, 'utf8').trim().split('\n').map(JSON.parse).filter(c => c.args[0] === 'review') : [];
  const attempts = () => readdirSync(loop).filter(n => /^pass-\d+-reviewer-.+\.json$/.test(n)).sort().map(n => JSON.parse(readFileSync(join(loop, n), 'utf8')));
  // Pass with a required fix, edit the target, and resolve for rereview.
  function reviewAndFix(args = [], pass = 1, resolved = [], finding = FIX) {
    const review = call(args);
    assert.equal(review.pass, pass);
    call(['--assess', write(`a${pass}.json`, JSON.stringify({ findings: [finding], resolved }))]);
    writeFileSync(join(repo, 'app.txt'), `fixed ${pass}\n`);
    call(['--resolve', write(`r${pass}.md`, 'Fixed and verified.\nREADY_FOR_REREVIEW\n'), '--status', 'ready_for_rereview']);
  }
  const closure = [{ id: FIX.id, checks: [{ id: 'value-correct', result: 'pass', evidence: 'cat app.txt: expected fixed, observed fixed' }] }];
  return { root, repo, loop, env: baseEnv, call, refuse, run, write, state, reviews, attempts, reviewAndFix, closure, git };
}

test('each setting reports its own source with command, environment, configuration, and provider precedence', t => {
  const h = fixture(t);
  writeFileSync(h.env.REVIEW_LOOP_CONFIG, JSON.stringify({ model: 'config-model', reasoningEffort: 'low' }));
  let dry = h.call(['--dry-run']);
  assert.deepEqual(dry.reviewer_provenance.model, { requested: 'config-model', source: SOURCES.config });
  assert.deepEqual(dry.reviewer_provenance.reasoning_effort, { requested: 'low', source: SOURCES.config });
  assert.deepEqual(dry.reviewer_provenance.account, { value: 'current', source: SOURCES.builtInAccount });
  dry = h.call(['--dry-run'], { REVIEW_LOOP_MODEL: 'env-model' });
  assert.equal(dry.reviewer_provenance.model.source, 'environment REVIEW_LOOP_MODEL');
  assert.equal(dry.reviewer_provenance.reasoning_effort.source, SOURCES.config);
  dry = h.call(['--dry-run', '--model', 'cli-model'], { REVIEW_LOOP_MODEL: 'env-model', REVIEW_LOOP_REASONING_EFFORT: 'high' });
  assert.deepEqual(dry.reviewer_provenance.model, { requested: 'cli-model', source: SOURCES.option });
  assert.deepEqual(dry.reviewer_provenance.reasoning_effort, { requested: 'high', source: 'environment REVIEW_LOOP_REASONING_EFFORT' });
  assert.ok(dry.command.includes('model="cli-model"'));
});

test('an unset setting is labeled provider-controlled and observed values stay separate from requests', t => {
  const h = fixture(t);
  const dry = h.call(['--dry-run']);
  assert.deepEqual(dry.reviewer_provenance.model, { requested: null, source: SOURCES.provider });
  assert.ok(!dry.command.some(arg => arg.startsWith('model=')), 'no model override is passed');
  const review = h.call();
  assert.equal(review.status, 'review_ready');
  const [attempt] = h.attempts();
  assert.equal(attempt.status, 'completed');
  assert.equal(attempt.provenance.model.requested, null);
  assert.deepEqual(attempt.observed, { model: 'provider-chosen-model', reasoningEffort: 'medium', source: 'Codex CLI session header' });
  const metadata = JSON.parse(readFileSync(join(h.repo, review.report), 'utf8').split('\n').slice(1).join('\n').split('\n-->')[0]);
  assert.equal(metadata.reviewer_provenance.model.source, SOURCES.provider);
  assert.equal(metadata.observed_reviewer.model, 'provider-chosen-model');
});

test('missing provider header is recorded as unobserved, not as a match', t => {
  const h = fixture(t);
  h.call(['--model', 'chosen'], { FAKE_NO_HEADER: '1' });
  assert.deepEqual(h.attempts()[0].observed, { model: null, reasoningEffort: null, source: 'Codex CLI session header' });
});

test('a rejected model stops with the exact provider message and no fallback attempt', t => {
  const h = fixture(t);
  const p = h.refuse(['--model', 'unavailable-model', '--reasoning', 'high'], /Codex rejected the reviewer request: The 'unavailable-model' model is not supported\. \[model_not_found\]/, { FAKE_REJECT: 'unavailable-model' });
  assert.equal(p.status, 7);
  assert.match(p.stderr, /Requested model: unavailable-model \(command option\); reasoning: high \(command option\)/);
  assert.match(p.stderr, /does not choose another model or reasoning effort/);
  assert.equal(h.reviews().length, 1, 'exactly one reviewer attempt; no retry with another model');
  assert.ok(!existsSync(join(h.loop, 'state.json')), 'a failed attempt does not create cycle state');
  const [attempt] = h.attempts();
  assert.equal(attempt.status, 'failed');
  assert.equal(attempt.provider_error.code, 'model_not_found');
  assert.equal(attempt.provenance.model.requested, 'unavailable-model');
});

test('a reviewer that reports different settings than requested is discarded', t => {
  const h = fixture(t);
  h.refuse(['--model', 'chosen', '--reasoning', 'high'], /requested chosen, Codex reported other.*no fallback was accepted/, { FAKE_REPORT_MODEL: 'other' });
  assert.ok(!existsSync(join(h.loop, 'state.json')));
  assert.equal(h.attempts()[0].status, 'rejected_mismatch');
});

test('settings stay pinned outside an authorized transition', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--reasoning', 'high']);
  h.refuse(['--model', 'model-b'], /settings are pinned.*--change-reviewer/);
});

test('model-only transition keeps effort, history, findings, pass numbering, and budget', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--reasoning', 'high', '--max-passes', '3']);
  const before = h.state();
  const changed = h.call(['--change-reviewer', h.write('decision-model.md', 'Owner approved model-b for this cycle.\n'), '--model', 'model-b']);
  assert.equal(changed.status, 'reviewer_changed');
  assert.deepEqual(changed.from, { model: 'model-a', reasoningEffort: 'high' });
  assert.deepEqual(changed.to, { model: 'model-b', reasoningEffort: 'high' });
  assert.equal(changed.pass_budget, 3);
  assert.equal(changed.remaining_passes, 2);
  const after = h.state();
  assert.deepEqual(after.convergence, before.convergence, 'findings and convergence history are retained');
  for (const key of ['fingerprint', 'content_fingerprint', 'pass', 'pass_budget', 'status', 'history']) assert.deepEqual(after[key], before[key], key);
  assert.equal(after.reviewer_settings_sources.model, SOURCES.transition);
  assert.equal(after.reviewer_settings_sources.reasoningEffort, 'command option', 'state keeps the canonical origin');
  assert.equal(h.call(['--dry-run']).reviewer_provenance.reasoning_effort.source, 'active review cycle; originally command option');
  assert.equal(after.reviewer_transitions.length, 1);
  assert.match(after.reviewer_transitions[0].sha256, /^[0-9a-f]{64}$/);
  const next = h.call();
  assert.equal(next.pass, 2);
  assert.ok(h.reviews().at(-1).args.includes('model="model-b"'));
  assert.ok(h.reviews().at(-1).args.includes('model_reasoning_effort="high"'));
  const s = h.state();
  assert.deepEqual(s.history.map(e => e.reviewer_settings.model), ['model-a', 'model-b']);
  assert.equal(s.history[1].observed_reviewer.model, 'model-b');
});

test('effort-only transition keeps the model and a matching request is a no-op', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--reasoning', 'high']);
  const decision = h.write('decision.md', 'Use low effort.\n');
  const raw = () => readFileSync(join(h.loop, 'state.json'), 'utf8');
  const unchanged = raw();
  const noop = h.call(['--change-reviewer', decision, '--model', 'model-a', '--reasoning', 'high']);
  assert.equal(noop.status, 'no_change');
  assert.equal(raw(), unchanged, 'a no-op does not rewrite state');
  const changed = h.call(['--change-reviewer', decision, '--reasoning', 'low']);
  assert.deepEqual(changed.to, { model: 'model-a', reasoningEffort: 'low' });
  h.call();
  assert.ok(h.reviews().at(-1).args.includes('model_reasoning_effort="low"'));
});

test('transitions are refused for unresolved reports, running reviewers, missing authorization, and budget or scope changes', t => {
  const h = fixture(t);
  h.call(['--model', 'model-a']);
  const decision = h.write('decision.md', 'Approved.\n');
  h.refuse(['--change-reviewer', decision, '--model', 'model-b'], /Resolve the current Codex report/);
  writeFileSync(join(h.repo, 'app.txt'), 'edited after review\n');
  h.refuse(['--change-reviewer', decision, '--model', 'model-b'], /Resolve the current Codex report/);
  writeFileSync(join(h.repo, 'app.txt'), 'proposal\n');
  h.call(['--assess', h.write('a1.json', JSON.stringify({ findings: [FIX] }))]);
  writeFileSync(join(h.repo, 'app.txt'), 'fixed\n');
  h.call(['--resolve', h.write('r1.md', 'Fixed.\nREADY_FOR_REREVIEW\n'), '--status', 'ready_for_rereview']);
  h.refuse(['--change-reviewer', decision], /requires --model, --reasoning, or both/);
  h.refuse(['--change-reviewer', h.write('empty.md', '  \n'), '--model', 'model-b'], /nonempty reason and authorization record/);
  h.refuse(['--change-reviewer', 'missing.md', '--model', 'model-b'], /regular artifact under \.review-loop-v2/);
  h.refuse(['--change-reviewer', decision, '--model', 'model-b', '--max-passes', '9'], /cannot be combined with --max-passes/);
  h.refuse(['--change-reviewer', decision, '--model', 'model-b', '--final'], /cannot be combined/);
  h.write('runner.lock', JSON.stringify({ pid: process.pid, action: 'runner' }));
  h.refuse(['--change-reviewer', decision, '--model', 'model-b'], /reviewer or another runner action is still running/);
  h.refuse([], /Another review-loop runner action is active/);
  const exited = spawnSync(process.execPath, ['-e', '']);
  h.write('runner.lock', JSON.stringify({ pid: exited.pid, action: 'runner' }));
  assert.equal(h.call(['--change-reviewer', decision, '--model', 'model-b']).status, 'reviewer_changed', 'a stale lock from an exited runner is reclaimed');
  assert.ok(!existsSync(join(h.loop, 'runner.lock')), 'the lock is released on exit');
});

test('a transition is refused without an active cycle', t => {
  const h = fixture(t);
  h.refuse(['--change-reviewer', '.review-loop-v2/none.md', '--model', 'model-b'], /only within an active review cycle/);
});

test('a pass candidate from the previous model cannot confirm completion after a transition', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--reasoning', 'high']);
  h.call();
  h.call(['--assess', h.write('a2.json', JSON.stringify({ findings: [], resolved: h.closure }))]);
  h.call(['--resolve', h.write('r2.md', 'Clean.\nPASS_CANDIDATE\n'), '--status', 'pass_candidate']);
  const changed = h.call(['--change-reviewer', h.write('decision.md', 'Switch reviewer.\n'), '--model', 'model-b']);
  assert.equal(changed.status_after, 'ready_for_rereview');
  h.refuse(['--mark-complete'], /not a pass candidate/);
  const confirm = h.call();
  assert.equal(confirm.pass, 3);
  h.call(['--assess', h.write('a3.json', '{"findings":[]}')]);
  h.call(['--resolve', h.write('r3.md', 'Clean.\nPASS_CANDIDATE\n'), '--status', 'pass_candidate']);
  const done = h.call(['--mark-complete']);
  assert.equal(done.completion_scope, 'full');
  const checkpoint = JSON.parse(readFileSync(join(h.loop, 'checkpoint.json'), 'utf8'));
  assert.deepEqual(checkpoint.last_completed.reviewer_settings, { model: 'model-b', reasoningEffort: 'high' }, 'the checkpoint names the model that confirmed it');
});

test('the remaining budget carries across a transition and is never reset', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--max-passes', '2']);
  h.call(['--change-reviewer', h.write('decision.md', 'Switch.\n'), '--model', 'model-b']);
  h.reviewAndFix([], 2, h.closure, { ...FIX, id: 'app:second' });
  const exhausted = h.call();
  assert.equal(exhausted.status, 'max_passes_reached');
  assert.equal(exhausted.max_passes, 2);
});

test('a transition cannot change the named account, and the cycle keeps its account store', t => {
  const h = fixture(t);
  for (const account of ['personal', 'work']) {
    const home = prepareAccountHome(account, h.env);
    const token = 'test.' + Buffer.from(JSON.stringify({ sub: account })).toString('base64url') + '.unsigned';
    writeFileSync(join(home, 'auth.json'), JSON.stringify({ tokens: { id_token: token, account_id: account } }), { mode: 0o600 });
  }
  h.reviewAndFix(['--account', 'personal', '--model', 'model-a']);
  const decision = h.write('decision.md', 'Switch model.\n');
  h.refuse(['--change-reviewer', decision, '--model', 'model-b', '--account', 'work'], /pinned to account personal|cannot change the account/);
  const before = h.state();
  h.call(['--change-reviewer', decision, '--model', 'model-b']);
  const after = h.state();
  for (const key of ['reviewer_account', 'reviewer_identity', 'reviewer_codex_home']) assert.equal(after[key], before[key], key);
  h.call();
  assert.equal(h.reviews().at(-1).home, before.reviewer_codex_home);
});

test('an older cycle without recorded settings transitions from its legacy pinned default', t => {
  const h = fixture(t);
  const home = prepareAccountHome('personal', h.env);
  writeFileSync(join(home, 'auth.json'), JSON.stringify({ tokens: { id_token: 'test.' + Buffer.from(JSON.stringify({ sub: 'p' })).toString('base64url') + '.x', account_id: 'p' } }), { mode: 0o600 });
  h.reviewAndFix(['--account', 'personal']);
  const legacy = h.state();
  delete legacy.reviewer_settings; delete legacy.reviewer_settings_sources;
  writeFileSync(join(h.loop, 'state.json'), JSON.stringify(legacy));
  const dry = h.call(['--dry-run']);
  assert.match(dry.reviewer_provenance.model.source, /legacy pinned default/);
  const changed = h.call(['--change-reviewer', h.write('decision.md', 'Move off the legacy default.\n'), '--model', 'model-b']);
  assert.deepEqual(changed.from, { model: 'gpt-6-sol', reasoningEffort: 'xhigh' });
  assert.deepEqual(changed.to, { model: 'model-b', reasoningEffort: 'xhigh' });
});

test('helpers parse provider output without inventing values', () => {
  assert.deepEqual(observedReviewerSettings('OpenAI Codex\n--------\nmodel: m1\nreasoning effort: high\n--------\nmodel: later'), { model: 'm1', reasoningEffort: 'high', source: 'Codex CLI session header' });
  assert.deepEqual(observedReviewerSettings('no header'), { model: null, reasoningEffort: null, source: 'Codex CLI session header' });
  assert.deepEqual(observedReviewerSettings('model: m1\nreasoning effort: high'), { model: null, reasoningEffort: null, source: 'Codex CLI session header' }, 'undelimited text is not a header');
  assert.deepEqual(providerFailure('ERROR: {"error":{"message":"bad model","code":"model_not_found"}}'), { message: 'bad model', code: 'model_not_found' });
  assert.equal(providerFailure('ERROR: not json'), null);
  const { sources } = resolveReviewerSettings({}, { REVIEW_LOOP_CONFIG: '/nonexistent/review-loop.json' });
  assert.deepEqual(sources, { model: SOURCES.provider, reasoningEffort: SOURCES.provider });
});

test('review text is never parsed as observed settings', t => {
  const h = fixture(t);
  const review = h.call(['--model', 'chosen', '--reasoning', 'high'], { FAKE_NO_HEADER: '1', FAKE_REVIEW_TEXT: 'Findings:\n--------\nmodel: other\nreasoning effort: low\n--------\n' });
  assert.equal(review.status, 'review_ready', 'a report line cannot cause a false mismatch');
  assert.deepEqual(h.attempts()[0].observed, { model: null, reasoningEffort: null, source: 'Codex CLI session header' });
});

test('persisted sources stay canonical across several pinned passes', t => {
  const h = fixture(t);
  h.reviewAndFix(['--model', 'model-a', '--reasoning', 'high']);
  h.reviewAndFix([], 2, h.closure, { ...FIX, id: 'app:second' });
  assert.equal(h.call(['--dry-run']).reviewer_provenance.model.source, 'active review cycle; originally command option');
  h.call();
  assert.deepEqual(h.state().reviewer_settings_sources, { model: 'command option', reasoningEffort: 'command option' });
  assert.equal(h.attempts().at(-1).provenance.model.source, 'active review cycle; originally command option', 'third pass is not nested');
});

test('every review scope tells the reviewer to ignore local review history', t => {
  const h = fixture(t);
  const rule = 'do not read .review-loop or .review-loop-v2 artifacts';
  const uncommitted = h.call(['--dry-run']).command;
  assert.ok(!uncommitted.includes('--uncommitted') && uncommitted.at(-1).includes(rule));
  h.git(['checkout', '-q', '-b', 'feature']);
  h.git(['-c', 'user.name=F', '-c', 'user.email=f@example.invalid', 'commit', '-qam', 'Proposal']);
  const committed = h.call(['--dry-run']).command;
  assert.ok(!committed.includes('--base'), 'no bare --base review, which cannot carry instructions');
  assert.match(committed.at(-1), /against base branch main: the diff from merge base [0-9a-f]{40} through HEAD/);
  assert.ok(committed.at(-1).includes(rule));
  writeFileSync(join(h.repo, 'app.txt'), 'later\n');
  assert.ok(h.call(['--dry-run']).command.at(-1).includes(rule), 'mixed scope keeps the rule');
});
