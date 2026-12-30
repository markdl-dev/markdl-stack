"""Per-user macOS scheduler. No credentials, model calls or PR code in discovery."""
import argparse
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(json.dumps(value, sort_keys=True, indent=2).encode())
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def read(path):
    return json.loads(path.read_text())


def discover(cfg, state=None):
    api = [cfg['gh'], 'api', '--hostname', 'github.com']
    url = 'repos/{repo}/pulls'.format(**cfg)
    anchor = json.loads(sp.check_output(api + [url + '/' + str(cfg['start']),
        '--jq', '{merged_at,number,merge_commit_sha,branch:.base.ref}'],
        text=True, timeout=30))
    start = anchor['merged_at']
    require(start and anchor['branch'] == cfg['branch'] and anchor['number'] == cfg['start'],
            'Cannot verify starting merge')
    rows = [f"{start}\t{anchor['number']}\t{anchor['merge_commit_sha']}"]
    # A merge updates even a years-old PR. Re-read the latest merge boundary
    # inclusively, and retain unprocessed work across incremental scans.
    cutoff = (state or {}).get('cursor', start)
    newest = cutoff
    page = 1
    while True:
        endpoint = (f"{url}?state=closed&base={cfg['branch']}&sort=updated"
                    f"&direction=desc&per_page=100&page={page}")
        batch = json.loads(sp.check_output(api + [endpoint, '--jq',
            'map({updated_at,merged_at,number,merge_commit_sha})'], text=True, timeout=120))
        for pr in batch:
            date = pr['merged_at']
            if date and date >= start:
                rows.append(f"{date}\t{pr['number']}\t{pr['merge_commit_sha']}")
                newest = max(newest, date)
        if len(batch) < 100 or batch[-1]['updated_at'] < cutoff:
            break
        page += 1
    events = select('\n'.join(rows), cfg['start'])
    if state is not None:
        state['cursor'] = newest
        return list(dict.fromkeys(state['pending'] + events))
    return events


def select(rows, start):
    events = set()
    for row in rows.splitlines():
        date, number, sha = row.split('\t')
        require(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', date)
                and number.isdigit() and re.fullmatch('[a-f0-9]{40}', sha), 'Bad merge')
        events.add((date, int(number), sha))
    anchor = [d for d, n, _ in events if n == start]
    require(len(anchor) == 1, 'Cannot verify starting merge')
    require(sum(d == anchor[0] for d, _, _ in events) == 1,
            'Ambiguous starting timestamp; confirm a different starting merge')
    return [f'{n}:{sha}' for d, n, sha in sorted(events) if d >= anchor[0]]


def dispatch(root, cfg, state, events):
    pending = [key for key in events if key not in state['done']]
    state.update(checked=int(time.time()), pending=pending)
    save(root/'state.json', state)
    if not pending or not cfg['live']:
        return
    # One new event per tick. A lost reply is not permission to repeat a write.
    key = next((k for k in pending if k not in state['held']), None)
    if not key:
        return
    controller = root/'controller'
    require(hashlib.sha256(controller.read_bytes()).hexdigest() == cfg['live'],
            'Controller changed')
    request = dict(event=key, repo=cfg['repo'], branch=cfg['branch'],
                   models=cfg['models'], mode=cfg['mode'])
    with (root/'admission').open('a') as gate:
        fcntl.flock(gate, fcntl.LOCK_EX)
        if (root/'paused').exists():
            return
        state['held'].append(key)
        save(root/'state.json', state)
        proc = sp.Popen([str(controller)], cwd=root, stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    try:
        output, _ = proc.communicate(json.dumps(request), timeout=3300)
    except sp.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise
    require(proc.returncode == 0, 'Controller failed; reconcile before retry')
    result = json.loads(output)
    allowed = {'issues-only': {'tracked'}, 'prs-only': {'draft'},
               'both': {'draft', 'tracked'}}[cfg['mode']] | {'clean', 'duplicate'}
    require(result.get('event') == key and result.get('repo') == cfg['repo']
            and result.get('outcome') in allowed
            and isinstance(result.get('evidence'), str) and result['evidence'].strip(), 'Incomplete receipt; reconcile before retry')
    state['done'][key] = result
    state['held'].remove(key)
    state['pending'].remove(key)
    save(root/'state.json', state)


def loaded(domain, label, plist):
    check = sp.run(['/bin/launchctl', 'print', domain+'/'+label],
                   text=True, capture_output=True)
    if check.returncode:
        require('Could not find service "'+label+'"' in check.stderr,
                'Cannot verify service absence')
        return False
    require(('\tpath = '+str(plist)) in check.stdout.splitlines(),
            'Service belongs to another plist')
    return True


def main():
    with ExitStack() as stack:
        return execute(stack)


def execute(stack):
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument('action', choices='preview install configure status run pause resume uninstall retry'.split())
    p.add_argument('repo')
    p.add_argument('--branch')
    p.add_argument('--start', type=int)
    p.add_argument('--models', type=Path)
    p.add_argument('--mode', choices=['both', 'issues-only', 'prs-only'])
    p.add_argument('--controller', type=Path)
    p.add_argument('--observe', action='store_true')
    p.add_argument('--event')
    a = p.parse_args()
    valid = {'install': {'branch','start','mode'}, 'retry': {'event'},
             'configure': {'models','mode','observe','controller'}}
    for key, value in vars(a).items():
        if key not in ('repo', 'action') and value is not None and value is not False:
            require(key in valid.get(a.action, set()), 'Unsupported option: ' + key)
    if a.branch is None:
        a.branch = 'main'
    repo = a.repo.lower()
    require(re.fullmatch(r'[a-z0-9-]+/[a-z0-9_.-]+', repo)
            and repo.split('/')[1] not in ('.', '..'), 'Expected owner/repo')
    label = 'dev.bug-duty.' + hashlib.sha256(repo.encode()).hexdigest()[:20]
    domain = f'gui/{os.getuid()}'
    root = Path.home()/'Library'/'Application Support'/'BugDuty'/label
    plist = Path.home()/'Library'/'LaunchAgents'/(label+'.plist')
    config, statefile = root/'config.json', root/'state.json'
    runner = root/'duty.py'
    action = a.action
    if action == 'preview':
        print(json.dumps(dict(repo=repo, label=label, root=str(root), interval=3600,
                              installed=plist.exists(), gh=shutil.which('gh'))))
        return
    require(sys.platform == 'darwin' and os.getuid() != 0, 'Use macOS login account')
    if action == 'install':
        require(not plist.exists() and not plist.is_symlink(), 'Existing plist')
        require(not root.exists(), 'Existing installation or partial state; inspect first')
        require(not loaded(domain, label, plist), 'Service already loaded')
        require(a.start and a.start > 0 and re.fullmatch('[A-Za-z0-9._/-]+', a.branch),
                'Provide --start merged-PR and a valid branch')
        require(not a.controller, 'Install observation first')
        gh = shutil.which('gh')
        require(gh and os.path.isabs(gh), 'Install GitHub CLI')
        cfg = dict(repo=repo, branch=a.branch, start=a.start, gh=gh, live=False,
                   python=sys.executable, mode=a.mode or 'prs-only', models={})
        discover(cfg)
        root.mkdir(mode=0o700, parents=True, exist_ok=False)
    require(root.is_dir() and not root.is_symlink() and root.stat().st_uid == os.getuid()
            and not root.stat().st_mode & 0o077, 'Missing or unsafe state directory')
    paused = root/'paused'
    if action not in ('status','pause'):
        lock = stack.enter_context((root/'lock').open('a'))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    args = [sys.executable, '-I', str(runner), 'run', repo]
    job = dict(Label=label, ProgramArguments=args, StartInterval=3600,
               StandardErrorPath=str(root/'errors.log'),
               EnvironmentVariables={'PATH': '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin'})
    if action == 'install':
        require(not plist.exists() and not plist.is_symlink() and not config.exists(),
                'Existing job or state: inspect before changing')
        with runner.open('xb') as dest:
            dest.write(Path(__file__).read_bytes())
        save(config, cfg)
        save(statefile, dict(done={}, held=[], pending=[]))
        plist.parent.mkdir(exist_ok=True)
        with plist.open('xb') as f:
            plistlib.dump(job, f)
        sp.run(['/bin/launchctl', 'bootstrap', domain, str(plist)], check=True)
        return
    cfg = read(config)
    state = read(statefile)
    args[0] = cfg['python']
    cfg['paused'] = paused.exists()
    require(cfg['repo'] == repo and not plist.is_symlink()
            and plistlib.loads(plist.read_bytes()) == job, 'Job mismatch; inspect manually')
    if action == 'status':
        active = loaded(domain, label, plist)
        print(json.dumps(dict(config=cfg, loaded=active, **state)))
    elif action == 'run':
        if cfg['paused']:
            return
        events = discover(cfg, state)
        if not paused.exists():
            dispatch(root, cfg, state, events)
    elif action == 'pause':
        with (root/'admission').open('a') as gate:
            fcntl.flock(gate, fcntl.LOCK_EX)
            paused.touch()
            print('Paused; already admitted work can finish. Active or held:',
                  read(statefile)['held'])
    elif action == 'resume':
        paused.unlink(missing_ok=True)
    elif action == 'configure':
        require(cfg['paused'], 'Pause before configuring')
        require(not (a.observe and a.controller), 'Choose observation or controller')
        if a.models:
            profiles = read(a.models)
            for stage in ('explore', 'repair', 'review'):
                for field in ('model', 'effort'):
                    require(re.fullmatch('[A-Za-z0-9._/-]+', profiles[stage][field]),
                            'Invalid profile')
            cfg['models'] = profiles
        if a.mode:
            cfg['mode'] = a.mode
        if a.observe:
            cfg['live'] = False
        if a.controller:
            require(cfg['models'] and a.controller.is_file(), 'Need profiles and approved executable')
            data = a.controller.read_bytes()
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
                f.write(data)
            os.chmod(f.name, 0o700)
            os.replace(f.name, root/'controller')
            cfg['live'] = hashlib.sha256(data).hexdigest()
        save(config, cfg)
    elif action == 'retry':
        require(cfg['paused'] and a.event in state['held'], 'Pause and reconcile held event')
        state['held'].remove(a.event)
        save(statefile, state)
    elif action == 'uninstall':
        require(cfg['paused'], 'Pause first')
        if loaded(domain, label, plist):
            sp.run(['/bin/launchctl', 'bootout', domain, str(plist)], check=True)
        plist.rename(root/'retired.plist')
        root.rename(root.with_name(label+'.retired.'+str(time.time_ns())))


if __name__ == '__main__':
    main()
