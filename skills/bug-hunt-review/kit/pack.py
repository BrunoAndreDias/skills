"""Builds the context every reviewer starts from: the brief, the changed files with line numbers, and where else the changed names are used."""
import math
import re
import shlex
import subprocess

BUDGET = 150_000
REMOVED_FILE_LINES = 120
NEAR_BUDGET = 50_000
AROUND = 2
NEAR_FILE_MAX = 32_000
LISTING_MAX = 9_000
USES_PER_NAME = 6
USES_MAX = 120
WIDTHS = (100_000, 25, 8, 3)

OTHER = re.compile(
    r'(\.(md|mdx|txt|rst|json|jsonl|lock|snap|svg|png|jpe?g|gif|webp|ico|woff2?|csv|map|pdf)$)'
    r'|((^|/)(docs?|e2e|tests?|__tests__|__snapshots__|fixtures|perf)/)'
    r'|(\.(test|spec)\.[a-z]+$)|([Ff]ixtures?\.[a-z]+$)'
    r'|((^|/)(yarn\.lock|pnpm-lock\.yaml|go\.sum|Cargo\.lock)$)',
    re.I,
)
STYLE = re.compile(r'\.(css|scss|less|html|webmanifest|service|timer|values|ya?ml|toml)$')
DECLARED = re.compile(r'(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\*?|const|let|var|class|interface|type|enum|def|fn|func|struct|trait)\s+([A-Za-z_$][\w$]{3,})')
WORD = re.compile(r'[A-Za-z_$][\w$]{3,}')


def git(*args):
    done = subprocess.run(['git', *args], capture_output=True, text=True, errors='replace')
    if done.returncode not in (0, 1):
        raise SystemExit(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


def sides(cmd):
    """What the diff compares: the revision before, the revision after (None is the working tree), and whether the files on disk are the after side."""
    span = next((a for a in cmd if '..' in a and not a.startswith('-')), None)
    if span:
        left, right = re.split(r'\.\.\.?', span, maxsplit=1)
        left, right = left or 'HEAD', right or 'HEAD'
        before = git('merge-base', left, right).strip() if '...' in span else left
        same = git('rev-parse', right + '^{tree}') == git('rev-parse', 'HEAD^{tree}')
        return before or left, right, same
    if cmd[:2] == ['git', 'show']:
        rev = next((a for a in cmd[2:] if not a.startswith('-')), 'HEAD')
        return rev + '^', rev, git('rev-parse', rev + '^{tree}') == git('rev-parse', 'HEAD^{tree}')
    revs = [a for a in cmd[2:cmd.index('--') if '--' in cmd else None] if not a.startswith('-')]
    if len(revs) > 1:
        return revs[0], revs[1], git('rev-parse', revs[1] + '^{tree}') == git('rev-parse', 'HEAD^{tree}')
    return (revs[0] if revs else 'HEAD'), None, True


def with_options(cmd, *options, paths=()):
    head = cmd[:cmd.index('--')] if '--' in cmd else cmd
    return [*head[1:], *options, *(['--', *paths] if paths else cmd[len(head):])]


def numbered(patch):
    """A unified diff with the new file's line number on every line."""
    out, line = [], 0
    for raw in patch.splitlines():
        hunk = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)', raw)
        if hunk:
            line = int(hunk.group(1))
            out.append('  ...')
        elif raw.startswith('+') and not raw.startswith('+++ '):
            out.append(f'{line:>4} +{raw[1:]}')
            line += 1
        elif raw.startswith('-') and not raw.startswith('--- '):
            out.append(f'     -{raw[1:]}')
        elif raw.startswith(' '):
            out.append(f'{line:>4}  {raw[1:]}')
            line += 1
    return '\n'.join(out[1:] if out[:1] == ['  ...'] else out)


def listing(paths):
    """The other source files, by folder, for finding a file without a search."""
    folders = {}
    for path in paths:
        folder, _, name = path.rpartition('/')
        folders.setdefault(folder or '.', []).append(name)
    text = '\n'.join(f'{folder}/ {" ".join(names)}' for folder, names in sorted(folders.items()))
    return text if len(text) <= LISTING_MAX else '\n'.join(f'{folder}/ ({len(names)} files)' for folder, names in sorted(folders.items()))[:LISTING_MAX]


def numbered_file(text):
    """The text with a number on every fifth line, enough to cite one."""
    return '\n'.join(f'{i} {line}' if i % 5 == 0 else line for i, line in enumerate(text.splitlines(), 1))


def changed_files(cmd):
    """(path, status, old path) of each changed file. The old path differs only for a rename."""
    fields = git(*with_options(cmd, '--name-status', '-z', '--format=' if cmd[1] == 'show' else '--no-color')).lstrip('\n').split('\0')
    files, i = [], 0
    while i + 1 < len(fields):
        status = fields[i].strip()[:1]
        old = fields[i + 1]
        i += 2 if status in 'RC' else 1
        files.append((fields[i], status, old if status == 'R' else fields[i]))
        i += 1
    return files


def render(cmd, files):
    """Each file's numbered diff, at the widest context the budget allows. The largest files narrow first."""
    level = {path: 0 for path, _, _ in files}
    status = {path: kind for path, kind, _ in files}
    paths = {path: list(dict.fromkeys([old, path])) for path, _, old in files}
    text = {}

    def draw(path):
        patch = git(*with_options(cmd, '--no-color', '--no-ext-diff', f'-U{WIDTHS[level[path]]}', paths=paths[path]))
        text[path] = numbered(patch[patch.find('\n@@') + 1:] if '\n@@' in patch else '')
        if status[path] == 'D':
            lines = text[path].splitlines()
            if len(lines) > REMOVED_FILE_LINES:
                text[path] = '\n'.join([*lines[:REMOVED_FILE_LINES], f'     ({len(lines) - REMOVED_FILE_LINES} more removed lines)'])

    for path in level:
        draw(path)
    while sum(map(len, text.values())) > BUDGET:
        wide = [p for p in text if level[p] < len(WIDTHS) - 1 and status[p] not in 'AD']
        if not wide:
            break
        largest = max(wide, key=lambda p: len(text[p]))
        level[largest] += 1
        draw(largest)
    left_out = []
    while sum(map(len, text.values())) > 2 * BUDGET:
        largest = max(text, key=lambda p: len(text[p]))
        left_out.append(largest)
        del text[largest]
    return text, level, left_out


def names_in(patches):
    """Top-level names the change declares or removes, removed ones first."""
    removed, added = [], []
    for patch in patches:
        for line in patch.splitlines():
            found = DECLARED.match(line[6:])
            if found and line[5:6] in ('+', '-'):
                (removed if line[5] == '-' else added).append(found.group(1))
    return list(dict.fromkeys(removed + added))


def unchanged_sources(after, changed):
    """(path, text) of every source file the change leaves alone."""
    listed = git('ls-tree', '-r', '-z', '--name-only', after) if after else git('ls-files', '-z')
    paths = [p for p in listed.split('\0') if p and p not in changed and not OTHER.search(p)]
    if not after:
        for path in paths:
            try:
                with open(path, encoding='utf-8') as file:
                    yield path, file.read()
            except (OSError, UnicodeDecodeError):
                pass
        return
    asked = '\n'.join(f'{after}:{p}' for p in paths).encode()
    data = subprocess.run(['git', 'cat-file', '--batch'], input=asked, capture_output=True, check=True).stdout
    at = 0
    for path in paths:
        end = data.index(b'\n', at)
        size = int(data[at:end].split()[-1]) if data[at:end].split()[-1].isdigit() else -1
        if size >= 0:
            yield path, data[end + 1:end + 1 + size].decode('utf-8', 'replace')
        at = end + 1 + (size + 1 if size >= 0 else 0)


def own_names(patches, marks):
    """The names on the lines with these marks that look like the code's own, not a plain word."""
    found = set()
    for patch in patches:
        for line in patch.splitlines():
            if line[5:6] in marks:
                found.update(w for w in WORD.findall(line[6:]) if len(w) > 5 or not w.islower())
    return found


def nearest(sources, patches, changed):
    """The unchanged files to show whole: those that define what the changed lines use, then those that call into the changed files."""
    names = own_names(patches, ('+', '-'))
    around = own_names(patches, (' ',)) - names
    owned = set(names_in(patches))
    stems = {re.sub(r'\.\w+$', '', path.rsplit('/', 1)[-1]) for path in changed if not OTHER.search(path)} - {'index', 'main'}
    links = re.compile(r"""['"][^'"\n]*/(?:%s)(?:\.\w+)?['"]""" % '|'.join(map(re.escape, sorted(stems)))) if stems else None
    seen = {path: names & set(WORD.findall(text)) for path, text in sources.items() if not STYLE.search(path)}
    spread = {}
    for found in seen.values():
        for name in found:
            spread[name] = spread.get(name, 0) + 1
    scores = {}
    for path, found in seen.items():
        text = sources[path]
        if len(text) > NEAR_FILE_MAX:
            continue
        declared = {m.group(1) for m in map(DECLARED.match, text.splitlines()) if m} | set(re.findall(r"case ['\"]([\w$]+)", text))
        defines = found & declared
        calls = found & owned
        if not defines and not calls and not (around & declared) and not (links and links.search(text)):
            continue
        rare = {n: math.log(1 + len(sources) / spread[n]) for n in found}
        worth = sum(4 + rare[n] for n in defines) + sum(3 + rare[n] for n in calls - defines) + 0.3 * sum(rare[n] for n in found - defines - calls)
        worth += AROUND * len(around & declared)
        worth += 5 if links and links.search(text) else 0
        scores[path] = worth / (len(text) + 2000) ** 0.4
    chosen, room = [], NEAR_BUDGET
    for path in sorted(scores, key=scores.get, reverse=True):
        if len(sources[path]) <= room:
            chosen.append(path)
            room -= len(sources[path])
    return chosen


def uses(names, sources):
    """Lines outside the changed files that use the changed names."""
    hits = {n: [] for n in names}
    for path, text in sources.items():
        if len(text) > 400_000 or hits.keys().isdisjoint(WORD.findall(text)):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for name in hits.keys() & set(WORD.findall(line)):
                hits[name].append(f'{path}:{number}: {line.strip()[:160]}')
    rows = []
    for name, found in hits.items():
        calls = [row for row in found if ' import ' not in row and ': import' not in row] or found
        if not calls or len(calls) > 40:
            continue
        rows += [f'{name}:', *(f'  {row}' for row in calls[:USES_PER_NAME])]
        if len(calls) > USES_PER_NAME:
            rows.append(f'  ({len(calls) - USES_PER_NAME} more)')
        if len(rows) > USES_MAX:
            break
    return '\n'.join(rows)


def build(brief_path, cmd):
    """The context text and a few facts about it, or None when the diff is empty."""
    files = changed_files(cmd)
    if not files:
        return None, {}
    before, after, on_disk = sides(cmd)
    code = [f for f in files if not OTHER.search(f[0])] or files
    other = [f for f in files if f not in code]
    text, level, left_out = render(cmd, code)
    changed = {path for path, _, _ in files}
    with open(brief_path, encoding='utf-8', errors='replace') as file:
        brief = file.read().strip()
    quoted = ' '.join(shlex.quote(a) for a in cmd)
    where = 'The files on disk are the changed version.' if on_disk else f'The files on disk are another version: read the changed one with `git show {after}:<path>`, and leave the working tree alone.'
    parts = [
        '# A code change\n',
        f'{where} The version before the change: `git show {before[:12]}:<path>`. The diff command: `{quoted}`.',
        "\n## The author's account of it\n",
        brief or '(none)',
        '\n## The changed source files\n',
        'Each line has its number in the changed file. `+` is added, `-` is removed. A file marked whole is all there: there is no need to open it again.',
    ]
    for path, status, old in code:
        if path in text:
            whole = status == 'A' or (level[path] == 0 and status != 'D')
            kind = {'A': 'new file, whole', 'D': 'removed file'}.get(status, 'whole' if whole else f'{WIDTHS[level[path]]} lines around each change')
            kind += f', renamed from {old}' if old != path else ''
            parts.append(f'\n### {path} ({kind})\n\n{text[path]}')
    if left_out:
        parts.append('\n### Too large to print here: read them with the diff command\n\n' + '\n'.join(left_out))
    if other:
        parts.append('\n## Docs, tests and data files it also changes\n\n' + '\n'.join(path for path, _, _ in other[:80]))
    sources = dict(unchanged_sources(after if not on_disk else None, changed))
    near = nearest(sources, text.values(), changed)
    found = uses(names_in(text.values()), {p: t for p, t in sources.items() if p not in near})
    if near:
        parts.append('\n## Unchanged files the change leans on\n\nEach is whole, with every fifth line numbered: there is no need to open it again.')
        parts += [f'\n### {path}\n\n{numbered_file(sources[path])}' for path in near]
    if found:
        parts.append('\n## Where other unchanged files use the changed names\n\n' + found)
    rest = listing(p for p in sources if p not in near)
    if rest:
        parts.append('\n## The other source files\n\n' + rest)
    return '\n'.join(parts), {'files': len(files), 'source': len(code), 'chars': sum(map(len, text.values())), 'near': near}
