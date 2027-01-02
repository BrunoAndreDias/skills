#!/usr/bin/env python3
"""review.py <brief-file> <diff command...>   Run from the repo root.

One reader session loads the change. Every hunter and the verifier is a fork of it, so
the change is paid for once and read from the prompt cache after that. This script
does all the carrying: no model starts the agents or copies their reports.

Prints the findings as a JSON array on stdout, and a one-line summary on stderr.
BUG_HUNT_LOG=<folder> also keeps what every agent was asked and answered."""
import concurrent.futures
import json
import os
import re
import shlex
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # a __pycache__ here would show up as a change in the repo under review
import pack

KIT = os.path.dirname(os.path.abspath(__file__))
HUNTERS = ('state', 'failures', 'journeys')
MODEL = os.environ.get('BUG_HUNT_MODEL', 'opencode-go/deepseek-v4.1-flash')
EFFORT = os.environ.get('BUG_HUNT_EFFORT', 'xhigh')
HUNTER_MODELS = {key: os.environ.get(f'BUG_HUNT_{key.upper()}_MODEL', MODEL) for key in HUNTERS}
HUNTER_EFFORTS = {key: os.environ.get(f'BUG_HUNT_{key.upper()}_EFFORT', EFFORT) for key in HUNTERS}
TURNS = 6
TIMEOUT = 900
SYSTEM = 'You review code changes in the repository in the current directory. Work offline. Read files and search as you need. Never edit files, commit, or switch branches.'


def flags(model, effort):
    return [
        '--model', model, '--effort', effort, '--output-format', 'json',
        '--system-prompt', SYSTEM, '--tools', 'Read,Grep,Glob,Bash',
        '--allowedTools', 'Read', 'Grep', 'Glob', 'Bash(git:*)', 'Bash(node:*)', 'Bash(npx:*)', 'Bash(python3:*)',
        '--setting-sources', '', '--strict-mcp-config', '--disable-slash-commands',
    ]
SEVERITIES = ('important', 'pre_existing', 'nit')
VERDICTS = ('confirmed', 'spec_conflict', 'unsettled')


class Session:
    """The forked `claude -p` sessions of one review, and what they cost."""

    def __init__(self, log):
        self.log = log
        self.reader = None
        self.reader_cost = 0.0
        self.cost = 0.0

    def ask(self, name, prompt, model=MODEL, effort=EFFORT):
        """One session's answer. The first call is the reader; every later one is a fork of it."""
        fork = ['--resume', self.reader, '--fork-session'] if self.reader else []
        env = {**os.environ, 'FORCE_PROMPT_CACHING_5M': '1'}
        done = subprocess.run(['claude', '-p', *flags(model, effort), *fork], input=prompt, capture_output=True, text=True, env=env, timeout=TIMEOUT)
        try:
            answer = json.loads(done.stdout)
        except ValueError:
            raise RuntimeError(f'{name}: claude exited with {done.returncode}: {(done.stderr or done.stdout).strip()[-600:]}')
        cost = answer.get('total_cost_usd') or 0.0
        self.cost += cost - (self.reader_cost if self.reader else 0.0)
        if self.log:
            with open(f'{self.log}/{name}.json', 'w') as file:
                json.dump({'prompt': prompt if self.reader else '(pack.md)', **answer}, file, indent=1)
        if answer.get('is_error'):
            raise RuntimeError(f"{name}: {str(answer.get('result'))[-600:]}")
        if not self.reader:
            self.reader, self.reader_cost = answer['session_id'], cost
        return answer.get('result') or ''

    def ask_json(self, name, prompt, usable, model=MODEL, effort=EFFORT):
        """The JSON value in an answer that passes `usable`, asked for twice at most."""
        for attempt in (name, name + '-again'):
            try:
                return parse(self.ask(attempt, prompt, model=model, effort=effort), usable)
            except (ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                failure = error
        raise RuntimeError(f'{name} gave no usable answer twice: {failure}')


def is_hunt(value):
    return isinstance(value, dict) and isinstance(value.get('findings'), list) and all(isinstance(f, dict) for f in value['findings'])


def is_ruling(value):
    return isinstance(value, list) and value != [] and all(isinstance(v, dict) and 'id' in v and v.get('verdict') for v in value)


def parse(text, usable):
    """The outermost JSON value in a reply that passes `usable`, whatever stands around it. A slip inside it must not make one of its parts pass for the whole."""
    decoder = json.JSONDecoder(strict=False)
    for found in re.finditer(r'[{\[]', text):
        try:
            value, _ = decoder.raw_decode(text, found.start())
        except ValueError:
            continue
        if usable(value):
            return value
    raise ValueError(f'no usable JSON in: {text[-300:]}')


def fill(name, **values):
    with open(f'{KIT}/{name}', encoding='utf-8') as file:
        text = file.read()
    return re.sub(r'\{\{(\w+)\}\}', lambda m: str(values[m.group(1)]), text)


def as_line(value):
    found = re.search(r'\d+', str(value or ''))
    return int(found.group()) if found else 0


def hunt(session):
    """Every hunter's reports, numbered, those on one file side by side."""
    def one(key):
        angle, _, leads = fill(f'hunters/{key}.md').partition('\n')
        found = session.ask_json(
            f'hunt-{key}',
            fill('hunter.md', ANGLE=angle, LEADS=leads.strip(), TURNS=TURNS),
            is_hunt,
            model=HUNTER_MODELS[key],
            effort=HUNTER_EFFORTS[key],
        )
        return [{**f, 'by': key} for f in found['findings'] if f.get('file') and f.get('summary')]

    with concurrent.futures.ThreadPoolExecutor(len(HUNTERS)) as pool:
        reports = [report for found in pool.map(one, HUNTERS) for report in found]
    reports.sort(key=lambda r: (r['file'], as_line(r.get('line'))))
    return [{**r, 'id': i} for i, r in enumerate(reports, 1)]


def verify(session, reports):
    """Each report's verdict, by id. One verifier reads them all, so it can tell which repeat each other."""
    asked = [{k: r.get(k) for k in ('id', 'file', 'line', 'summary', 'failure_scenario')} for r in reports]

    def complete(value):
        return is_ruling(value) and {r['id'] for r in reports} <= {as_line(v['id']) for v in value}

    answer = session.ask_json('verify', fill('verifier.md', REPORTS=json.dumps(asked, indent=1, ensure_ascii=False)), complete)
    return {as_line(v.get('id')): v for v in answer}


def refuted(verdict):
    """Whether the verifier named the line of code that stops the scenario."""
    return verdict.get('verdict') == 'refuted' and bool(re.search(r'(?:[./][\w-]+|\b[A-Z]\w*):\d+', str(verdict.get('evidence') or '')))


def original(number, verdicts, known):
    """The report this one repeats, or itself. Reports that name each other come down to the lowest number."""
    trail = [number]
    while True:
        same = as_line(verdicts.get(trail[-1], {}).get('dup_of'))
        if same not in known or same == trail[-1]:
            return trail[-1]
        if same in trail:
            return min(trail[trail.index(same):])
        trail.append(same)


def named(value):
    """Whether the verifier wrote something here, since a model may write the word null."""
    return str(value or '').strip().strip('."').lower() not in ('', 'null', 'none', 'n/a', 'false')


def grade(verdict, ruling):
    """Important when a user meets it in ordinary use or it can lose saved data. The same bug from before the change is pre_existing."""
    everyday = named(verdict.get('goal')) and named(verdict.get('sees')) and verdict.get('often') in ('weekly', 'monthly')
    if ruling == 'unsettled' or not (everyday or named(verdict.get('data_loss'))):
        return 'nit'
    return 'pre_existing' if named(verdict.get('pre_existing')) else 'important'


def settle(reports, verdicts):
    """The findings that survive, graded, worst first. A report goes when a line of code stops it, or when what it describes breaks nothing."""
    def dropped(verdict):
        return refuted(verdict) or verdict.get('verdict') in ('confirmed', 'spec_conflict') and not named(verdict.get('breaks'))

    known = {r['id'] for r in reports if not dropped(verdicts.get(r['id'], {}))}
    kept = []
    for report in reports:
        verdict = verdicts.get(report['id'], {})
        if report['id'] not in known or original(report['id'], verdicts, known) != report['id']:
            continue
        ruling = verdict.get('verdict') if verdict.get('verdict') in VERDICTS else 'unsettled'
        kept.append({
            'file': report['file'],
            'line': as_line(verdict.get('line')) or as_line(report.get('line')) or None,
            'summary': report['summary'],
            'failure_scenario': report.get('failure_scenario') or '',
            'severity': grade(verdict, ruling),
            'verdict': ruling,
        })
    return sorted(kept, key=lambda f: (SEVERITIES.index(f['severity']), VERDICTS.index(f['verdict'])))


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    started = time.time()
    cmd = sys.argv[2:] if len(sys.argv) > 3 else shlex.split(sys.argv[2])
    context, _ = pack.build(sys.argv[1], cmd)
    if context is None:
        print('[]')
        return
    log = os.environ.get('BUG_HUNT_LOG')
    if log:
        os.makedirs(log, exist_ok=True)
        with open(f'{log}/pack.md', 'w') as file:
            file.write(context)
    session = Session(log)
    session.ask('reader', fill('reader.md', PACK=context))
    reports = hunt(session)
    verdicts = verify(session, reports) if reports else {}
    findings = settle(reports, verdicts)
    if log:
        with open(f'{log}/stages.json', 'w') as file:
            json.dump({'reports': reports, 'verdicts': list(verdicts.values()), 'cost': session.cost}, file, indent=1, ensure_ascii=False)
    print(json.dumps(findings, ensure_ascii=False, indent=1))
    print(f'review: {len(findings)} findings from {len(reports)} reports, ${session.cost:.2f}, {time.time() - started:.0f}s', file=sys.stderr)


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(f'review failed: {error}')
