"""Queue worker for the CMS apply workflow (runs on GitHub Actions ubuntu runners).

Why a worker instead of a single apply + push step:
- A save is a commit that adds cms/inbox/<id>.json. Two saves in quick succession
  (two tabs, two devices, retries) produce two commits and two queued workflow
  runs. The worker always resets to the latest origin/main first, drains every
  pending request in filename order, commits each result, and pushes once.
  If someone pushes while the build runs, the push is rejected and the whole pass
  is retried from the new origin/main, so no request is applied twice or lost.
- A failing request is rolled back on its own, moved to cms/failed/ together
  with the error output, and the rest of the queue continues. This keeps a bad
  request from blocking later saves forever.
- After a successful pass, admin-uploaded photos (cms-*.jpg in the repo root)
  that are no longer referenced by any data file, failed request or pending
  inbox request are removed.

Exit code is non-zero when at least one request was rejected (changes from other
requests are still committed and pushed). Prints one JSON summary line at the end.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / 'cms' / 'inbox'
FAILED = ROOT / 'cms' / 'failed'
UPLOAD_RE = re.compile(r'^cms-(?:\d+|new)-\d+\.jpg$')
MAX_PASSES = 6


def git(*args, check=True):
    r = subprocess.run(['git', *args], cwd=str(ROOT), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {(r.stderr or r.stdout).strip()[-500:]}")
    return r


def reset_to_remote():
    git('fetch', 'origin', '+refs/heads/main:refs/remotes/origin/main')
    git('reset', '--hard', 'origin/main')
    git('clean', '-fdq')


def inbox_files():
    return sorted(INBOX.glob('*.json')) if INBOX.is_dir() else []


def commit(message):
    git('add', '-A')
    if git('diff', '--cached', '--quiet', check=False).returncode == 0:
        return False
    git('commit', '-q', '-m', '[cms-build] ' + message[:120])
    return True


def last_error(output):
    for line in reversed(output.strip().splitlines()):
        if line.strip():
            return line.strip()[:300]
    return '未知错误'


def prune_orphan_uploads():
    """Delete admin uploads that nothing references any more."""
    refs = []
    for rel in ('atlas.html', 'data/shared-content.js', 'stays.html', 'cms/archive.json'):
        p = ROOT / rel
        if p.exists():
            refs.append(p.read_text(encoding='utf-8', errors='replace'))
    if FAILED.is_dir():
        for p in sorted(FAILED.glob('*.json')):
            refs.append(p.read_text(encoding='utf-8', errors='replace'))
    if INBOX.is_dir():
        for p in sorted(INBOX.glob('*.json')):
            refs.append(p.read_text(encoding='utf-8', errors='replace'))
    blob = '\n'.join(refs)
    removed = []
    for p in sorted(ROOT.glob('cms-*.jpg')):
        if UPLOAD_RE.match(p.name) and p.name not in blob:
            p.unlink()
            removed.append(p.name)
    return removed


def run_request(path):
    proc = subprocess.run([sys.executable, 'tools/cms_apply.py', str(path)], cwd=str(ROOT),
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    return proc


def main():
    handled, rejected = [], []
    for _pass in range(MAX_PASSES):
        reset_to_remote()
        progressed = True
        while progressed:
            progressed = False
            for f in inbox_files():
                payload = f.read_bytes()
                name = f.name
                try:
                    summary = (json.loads(payload.decode('utf-8')).get('summary') or '').strip()
                except Exception:
                    summary = ''
                proc = run_request(f)
                if proc.returncode != 0:
                    # Discard any partial source/derived edits from the failed request.
                    git('reset', '--hard', 'HEAD')
                    git('clean', '-fdq')
                    FAILED.mkdir(parents=True, exist_ok=True)
                    (FAILED / name).write_bytes(payload)
                    output = ((proc.stdout or '') + '\n' + (proc.stderr or '')).strip()
                    (FAILED / (name + '.error.txt')).write_text(output[-4000:] + '\n',
                                                                encoding='utf-8', newline='\n')
                    # The reset above restored the inbox file; move it out of the queue.
                    (INBOX / name).unlink(missing_ok=True)
                    commit(f'reject change request {name}')
                    err = last_error(output)
                    rejected.append({'file': name, 'summary': summary, 'error': err})
                    print(f'REJECTED {name} ({summary}): {err}', flush=True)
                    progressed = True
                    break  # inbox changed; restart the scan on the updated tree
                handled.append({'file': name, 'summary': summary,
                                'created': (json.loads(proc.stdout).get('created') if proc.stdout.strip().startswith('{') else [])})
                commit(summary or ('apply ' + name))
                print(f'APPLIED {name} ({summary})', flush=True)
                progressed = True
                break

        removed = prune_orphan_uploads()
        if removed:
            commit('prune unused CMS uploads')
            print('PRUNED uploads: ' + ', '.join(removed), flush=True)

        ahead = int((git('rev-list', '--count', 'origin/main..HEAD').stdout or '0').strip() or 0)
        if ahead:
            push = git('push', 'origin', 'HEAD:main', check=False)
            if push.returncode != 0:
                print('push rejected (remote moved), retrying from latest main: ' + last_error(push.stderr), flush=True)
                continue
        # Check whether more requests arrived while we were building.
        git('fetch', 'origin', '+refs/heads/main:refs/remotes/origin/main')
        pending = git('ls-tree', '-r', '--name-only', 'origin/main', 'cms/inbox', check=False).stdout.split()
        if any(p.endswith('.json') for p in pending):
            continue
        break
    else:
        print('CMS_WORKER: gave up after too many retries', file=sys.stderr)
        return 1

    applied = list({h['file']: h for h in handled}.values())
    rejected = list({r['file']: r for r in rejected}.values())
    print(json.dumps({'applied': applied, 'rejected': rejected}, ensure_ascii=False))
    return 1 if rejected else 0


if __name__ == '__main__':
    raise SystemExit(main())
