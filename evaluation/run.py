"""Run from the repo root with Python 3.11+ and Codex CLI. See protocol.md."""
import concurrent.futures
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'runs'
CONFIG = json.loads((ROOT / 'tasks.json').read_text())
NAME = CONFIG['skill']
MODEL = 'gpt-6.3-astra'
FLAGS = ['-c', f'model="{MODEL}"', '-c', 'model_reasoning_effort="medium"',
         '-c', 'approval_policy="never"', '--disable', 'plugins', '--disable', 'hooks',
         '--disable', 'shell_snapshot', '--disable', 'omit_skill_descriptions']
EXEC = ['codex', 'exec', *FLAGS, '--no-subagents', '--no-read-memories', '--web-search',
        'disabled', '--ignore-user-config', '--ignore-rules', '--ephemeral',
        '--skip-git-repo-check', '-s', 'read-only', '--json']
AUTH = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))/'auth.json'


def execute(prompt, package=None, files=None):
    with tempfile.TemporaryDirectory(prefix='trial-', dir='/private/tmp') as temp:
        base = Path(temp)
        home, cli, cwd = base/'home', base/'cli', base/'work'
        for path in (home, cli, cwd):
            path.mkdir()
        (cli/'auth.json').symlink_to(AUTH)
        env = {k: v for k, v in os.environ.items() if not k.startswith('CODEX_')}
        env.update(HOME=str(home), CODEX_HOME=str(cli), TMPDIR=temp)
        if package:
            package(cli/'skills'/NAME)
        for name, content in (files or {}).items():
            path = cwd/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

        def call(args, data=''):
            result = subprocess.run(args, input=data, capture_output=True, text=True,
                                    cwd=cwd, env=env, timeout=240)
            if result.returncode:
                raise RuntimeError(result.stderr[-500:] + result.stdout[-500:])
            return result.stdout
        preview = call(['codex', 'debug', 'prompt-input', *FLAGS, 'probe'])
        assert ('/'+NAME+'/SKILL.md' in preview) == bool(package)
        assert str(ROOT.parent) not in preview and str(Path.home()/'.agents') not in preview
        assert package or NAME not in preview
        start = time.monotonic()
        events = [json.loads(s) for s in call([*EXEC, '-'], prompt).splitlines()]
        seconds = round(time.monotonic()-start, 3)
        items = [e['item'] for e in events if e['type']=='item.completed']
        answer, = [i['text'] for i in items if i.get('phase')=='final_answer']
        usage, = [e['usage'] for e in events if e['type']=='turn.completed']
        commands = [i for i in items if i['type']=='command_execution']
        trace = [{'cmd':i['command'].replace(temp,'$TRIAL'), 'exit':i['exit_code'],
                  'target': NAME+'/SKILL.md' in i['command'] or
                            'name: '+NAME in i['aggregated_output']} for i in commands]
        return dict(answer=answer, seconds=seconds, usage=usage, trace=trace,
                    trigger=any(c['target'] and c['exit']==0 for c in trace),
                    thread=events[0]['thread_id'], catalog=bool(package))


def stage(arm, path):
    path.mkdir(parents=True)
    if arm=='A':
        shutil.copytree(ROOT.parent/'skills'/NAME, path, dirs_exist_ok=True)
    else:
        shutil.copyfile(ROOT/'candidate.md', path/'SKILL.md')


def run(job):
    case, arm, rep = job
    dest = OUT/f'{case}-{arm}{rep}.json'
    if dest.exists():
        return
    task = CONFIG['tasks'][case]
    package = None if arm=='C' else lambda p: stage(arm, p)
    record = execute(task['prompt'], package, task.get('files'))
    record.update(case=case, arm=arm, rep=rep, id=uuid.uuid4().hex[:10])
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(dest.name, record['seconds'], flush=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    rng = random.Random(701)
    jobs = []
    for rep in range(1,4):
        block = [(case, arm, rep) for case in CONFIG['tasks'] for arm in 'ABC']
        rng.shuffle(block)
        jobs.extend(block)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(run, jobs))
