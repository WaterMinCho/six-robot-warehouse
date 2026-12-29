"""브랜치와 PR에서 고칠 것을 찾아 PR에 댓글 하나로 알려 줌. PR에 든 코드는 받지도 실행하지도 않음."""
import datetime
import functools
import json
import os
import re
import subprocess
import sys
import time

REPO = os.environ['GH_REPO']
OWNER = REPO.split('/')[0]
MAIN = 'main'
MARK = '<!-- pr-check'
FOLDERS = {name.lower(): name for name in ('Quaclon', 'TowBot', 'ForkLift', 'LeRobot_SO101', 'M0609', 'Wall_E', 'common')}
NAMES = '|'.join(FOLDERS)
ROBOTS = set(FOLDERS.values()) - {'common'}


def api(path, *options):
    result = subprocess.run(['gh', 'api', f'repos/{REPO}/{path}', *options], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f'{path}: {result.stderr.strip()}')
    return json.loads(result.stdout) if result.stdout.strip() else None


def pages(path):
    return [item for page in api(path, '--paginate', '--slurp') for item in page]


@functools.cache
def pulls(state):
    return pages(f'pulls?state={state}&per_page=100')


@functools.cache
def commits_of(number):
    return {commit['sha']: commit for commit in pages(f'pulls/{number}/commits?per_page=100')}


@functools.cache
def main_files():
    return {item['path']: item['sha'] for item in api(f'git/trees/{MAIN}?recursive=1')['tree']}


def changed_files(number):
    """합쳐지면 main에서 내용이 달라지는 파일. main에 이미 같은 내용으로 있는 파일은 뺌."""
    head = {}
    for file in pages(f'pulls/{number}/files?per_page=100'):
        head[file['filename']] = None if file['status'] == 'removed' else file['sha']
        if file.get('previous_filename'):  # 옮긴 파일은 원래 자리에서 없어짐.
            head[file['previous_filename']] = None
    return {name for name, sha in head.items() if main_files().get(name) != sha}


def own_files(number, skip):
    """이번 PR의 커밋이 바꾼 파일마다, 그 파일을 처음 바꾼 커밋. 이미 합쳐진 PR의 커밋(skip)과 main을 합친 커밋은 보지 않음."""
    first = {}
    for sha, commit in commits_of(number).items():
        if sha not in skip and len(commit['parents']) < 2:
            for file in api(f'commits/{sha}')['files']:
                for name in filter(None, (file['filename'], file.get('previous_filename'))):
                    first.setdefault(name, commit)
    return first


def undo(first, names):
    """되돌리는 순서. 어느 커밋을 눌러야 하는지 커밋 번호와 메시지로 알려 줌."""
    commits = {commit['sha']: commit for commit in map(first.get, sorted(names)) if commit}.values()
    which = ', '.join(code(f'{commit["sha"][:7]} {commit["commit"]["message"].splitlines()[0][:30]}') for commit in commits)
    which = which or '이번 PR에서 그 파일을 처음 바꾼'  # main을 합치다가 바뀐 파일은 커밋을 찾지 못함.
    return (f'SourceGit의 커밋 목록에서 {which} 커밋을 누르고, CHANGES에서 그 파일을 우클릭 → **Reset to Parent Revision**을 누른 다음 '
            '커밋하고 push하면 PR에서 빠집니다. 새로 만든 파일은 지워집니다.')


def works(commits):
    # main을 합친 커밋은 누구의 작업도 아니라서 뺌.
    return {sha for sha, commit in commits.items() if len(commit['parents']) < 2}


def contains(head, commit):
    return api(f'compare/{commit}...{head}?per_page=1')['merge_base_commit']['sha'] == commit


def code(name):
    return '`' + name.replace('`', '') + '`'


def listed(names, most=5):
    names = sorted(names)
    rest = f' 외 {len(names) - most}개' if len(names) > most else ''
    return ', '.join(map(code, names[:most])) + rest


def find_problems(pr):
    """(종류, 댓글에 적을 문장)을 하나씩 내보냄."""
    head, base, author = pr['head'], pr['base']['ref'], pr['user']['login']
    ref = head['ref']
    if (head['repo'] or {}).get('full_name') != REPO:
        yield 'fork', ('**fork한 저장소에서 올린 PR이라 자동으로 합쳐지지 않습니다.** 스터디원이면 초대를 수락한 다음, '
                       f'작업하던 `{REPO.split("/")[1]}` 폴더의 터미널에서 `git remote set-url origin https://github.com/{REPO}.git`을 실행해 주세요. '
                       '그다음 SourceGit에서 **Push**를 누르고 PR을 새로 올린 뒤, 이 PR은 닫으면 됩니다.')
        return
    if ref == MAIN:
        yield 'reverse', (f'**`{MAIN}`을 {code(base)}에 합치는 PR이라 방향이 반대입니다.** 아래의 **Close pull request**를 누르고, '
                          f'새 PR을 만들 때 base는 `{MAIN}`, compare는 {code(base)}로 골라 주세요.')
        return

    changed = changed_files(pr['number'])
    borrowed, first = False, None
    if base != MAIN:
        # 커밋, 충돌, 폴더는 합칠 곳을 바꾼 다음에 다시 계산되므로 그때 확인함.
        yield 'base', (f'**합칠 곳이 `{MAIN}`이 아니라 {code(base)}입니다.** PR 제목 옆의 연필 아이콘을 누르고, '
                       f'바로 아래의 {code(base)} → `{MAIN}` → **Change base**를 누르면 바뀝니다.')
    else:
        borrowed, merged = yield from commit_problems(pr, changed)
        if merged:  # 이미 합쳐진 PR의 커밋이 바꾼 파일은 이번 작업이 아니라서 뺌.
            first = own_files(pr['number'], merged)
            changed &= first.keys()
    touched = {name.split('/')[0] for name in changed} & ROBOTS
    branch, title = (FOLDERS[found[1].lower()] if found else None for found in (
        re.match(rf'({NAMES})/.', ref, re.I | re.A), re.match(rf'({NAMES}) ?: ?\S', pr['title'], re.I | re.A)))
    # 공용 작업은 저장소 주인만 하므로, 다른 사람이 적은 common은 본인 폴더로 치지 않음.
    claimed = {name for name in (branch, title) if name and (name != 'common' or author == OWNER)}

    if base == MAIN and not borrowed:
        others = {name for name in changed if name.split('/')[0] in touched - claimed} if 'common' not in claimed else set()
        common = {name for name in changed if name.split('/')[0] not in ROBOTS} if author != OWNER else set()
        if (others or common) and first is None:
            first = own_files(pr['number'], set())
        if not others:
            pass
        elif claimed and len(touched) == 1:
            where = '과 '.join(label for label, name in (('브랜치 이름', branch), ('제목', title)) if name in claimed)
            folder = next(iter(touched))
            yield 'name', (f'**{where}의 로봇 이름은 {listed(name.lower() for name in claimed)}인데, 바뀐 파일은 `{folder}` 폴더에만 있습니다.** '
                           f'`{folder}` 작업이면 브랜치는 그대로 두고, 제목 옆의 연필 아이콘을 눌러 제목을 `{folder.lower()}: 작업 내용`으로 고쳐 주세요. '
                           f'다른 분의 폴더를 실수로 바꾼 것이면 되돌려 주세요. {undo(first, others)}')
        elif claimed or len(touched) > 1:
            what = '다른 로봇의 폴더가' if claimed else '로봇 폴더 여러 개가 함께'
            yield 'folder', f'**{what} 바뀌었습니다: {listed(others)}** 본인 폴더 밖에서 바꾼 파일은 되돌려 주세요. {undo(first, others)}'
        if common:
            yield 'common', (f'**공용 파일이 바뀌었습니다: {listed(common)}** 공용 파일은 `WaterMinCho`가 관리합니다. '
                             f'이 PR에서는 되돌리고, 필요한 내용을 채널에 알려 주세요. {undo(first, common)}')

    hint = (next(iter(touched)) if len(touched) == 1 else branch or title or '로봇이름').lower()
    named = touched & {branch, title}  # 브랜치와 제목에 적은 로봇 가운데 실제로 파일이 바뀐 쪽
    if not ref.startswith('revert-'):  # GitHub의 Revert 버튼으로 만든 PR은 이름을 그대로 둠.
        if not title:
            yield 'title', (f'**PR 제목을 `{hint}: 작업 내용` 형식으로 적어 주세요.** 합쳐지면 이 제목이 {MAIN}의 커밋 이름이 됩니다. '
                            '제목 옆의 연필 아이콘을 누르면 바꿀 수 있습니다.')
        elif branch and branch != title and named != {title}:
            fix = f'바뀐 파일은 `{branch}` 폴더에 있으니, 제목 옆의 연필 아이콘을 눌러 제목을 `{branch.lower()}: 작업 내용`으로' if named == {branch} else '어느 로봇의 작업인지 확인하고, 제목 옆의 연필 아이콘을 눌러 제목을'
            yield 'title', f'**제목과 브랜치 이름의 로봇이 다릅니다(제목 {code(title.lower())}, 브랜치 {code(branch.lower())}).** {fix} 고쳐 주세요.'
        if not branch:
            yield 'branch', (f'**브랜치 이름이 `로봇이름/작업-이름` 형식이 아닙니다: {code(ref)}** '
                             f'이 PR은 그대로 진행하고, 다음 브랜치부터 `{hint}/작업-이름`처럼 띄어쓰기 없이 만들어 주세요.')
        elif title and branch != title and named == {title}:
            yield 'branch', (f'**제목과 브랜치 이름의 로봇이 다릅니다(제목 {code(title.lower())}, 브랜치 {code(branch.lower())}).** '
                             f'바뀐 파일은 `{title}` 폴더에 있습니다. 이 PR은 그대로 진행하고, 다음 브랜치부터 `{title.lower()}/작업-이름`처럼 만들어 주세요.')
    text = re.sub(r'<!--.*?-->', '', pr['body'] or '', flags=re.S)
    if not re.sub(r'^#+ .*$|[\s*>-]', '', text, flags=re.M):  # 양식의 제목과 빈 목록만 남아 있는지
        yield 'body', '**본문이 비어 있습니다.** 본문 오른쪽 위의 **···** → **Edit**를 누르고, 한 일과 리뷰어가 봐 줬으면 하는 곳을 적어 주세요.'


def commit_problems(pr, changed):
    """다른 PR의 커밋이 섞였는지, main과 충돌이 났는지 봄. 아직 합쳐지지 않은 PR의 커밋이 섞였는지와, 이미 합쳐진 PR의 커밋을 돌려줌."""
    number, head, author = pr['number'], pr['head'], pr['user']['login']
    commits = commits_of(number)
    mine, merged = works(commits), set()
    conflict = pr['mergeable'] is False
    merge = (f'SourceGit에서 {code(head["ref"])} 브랜치를 더블클릭하고 **Fetch**를 누른 다음, 왼쪽 REMOTES → origin → {MAIN}을 우클릭해서 '
             f'**Merge origin/{MAIN} into {head["ref"]}...** 를 눌러 주세요.')
    for old in pulls('closed'):
        if old['merged_at'] and old['base']['ref'] == MAIN and old['head']['sha'] in commits:
            merged |= commits_of(old['number']).keys()
            if not contains(head['sha'], old['merge_commit_sha']):
                fix = '아래 충돌을 해결하면 같이 정리됩니다.' if conflict else f'{merge} 그다음 **Push**를 누르면 **Files changed**에 이번에 작업한 것만 남습니다.'
                yield 'merged', (f'**이미 합쳐진 #{old["number"]} PR의 커밋이 들어 있습니다.** {fix} '
                                 f'다음 작업부터는 {MAIN}에서 새 브랜치를 만들어 주세요.')

    mine -= merged
    borrowed = False
    for other in pulls('open'):
        theirs = works(commits_of(other['number'])) if other['number'] != number else set()
        shared = theirs & mine
        if not shared:
            continue
        writers = {(commits[sha]['author'] or {}).get('login') for sha in shared}
        opener = other['user']['login']
        if opener != author and None not in writers:
            took, gave = opener in writers, author in writers
        else:  # 한 사람의 PR끼리 겹치거나 누가 썼는지 모르면, 한쪽이 다른 쪽의 커밋을 다 담고 있는지로 가름.
            took, gave = not mine < theirs, not theirs < mine
        if not took:
            continue
        borrowed = True
        if gave:
            yield 'overlap', (f'**#{other["number"]} PR과 같은 커밋 {len(shared)}개가 들어 있습니다.** **Files changed** 탭에서 이번 작업만 들어 있는지 확인해 주세요. '
                              '두 PR의 내용이 같으면 어느 쪽을 닫을지 채널에서 정하고, 일부만 겹치면 닫지 말고 채널에 알려 주세요.')
        else:
            yield 'open', (f'**아직 합쳐지지 않은 #{other["number"]} PR의 커밋 {len(shared)}개가 들어 있습니다.** '
                           f'그 작업이 필요하면 #{other["number"]} PR이 합쳐질 때까지 기다려 주세요. 필요 없으면 {MAIN}에서 새 브랜치를 만들고, '
                           'SourceGit의 커밋 목록에서 이번에 작업한 커밋을 오래된 것부터 우클릭 → **Cherry-Pick Commit...** 으로 옮긴 다음, '
                           'push해서 PR을 새로 올리고 이 PR은 닫아 주세요.')

    if conflict:
        base = pr['base']['ref']  # PR에 적힌 base 커밋은 PR을 올린 때의 것이라서, 브랜치 이름으로 지금 main과 비교함.
        start = api(f'compare/{base}...{head["sha"]}?per_page=1')['merge_base_commit']['sha']
        both = changed & {file['filename'] for file in api(f'compare/{start}...{base}').get('files', [])}
        where = f'양쪽에서 바뀐 파일은 {listed(both)}입니다. ' if both else ''
        yield 'conflict', (f'**`{MAIN}`의 최신 코드와 충돌이 났습니다.** {where}{merge} '
                           '충돌이 난 파일마다 **MERGE**를 눌러 필요한 코드만 남기고 **SAVE & STAGE**를 누른 다음, **CONTINUE** → **Push**를 누르면 됩니다. '
                           '충돌이 남아 있으면 기본 검사가 실행되지 않습니다.')
    return borrowed, merged


def marked(number):
    return [comment for comment in pages(f'issues/{number}/comments?per_page=100')
            if comment['user']['login'] == 'github-actions[bot]' and comment['body'].startswith(MARK)]


def remove(comment):
    try:
        api(f'issues/comments/{comment["id"]}', '-X', 'DELETE')
    except RuntimeError:  # 같은 때에 실행된 확인이 먼저 지웠음.
        pass


def check(number, sweep=False):
    pr = api(f'pulls/{number}')
    for _ in range(10):  # 충돌이 났는지는 GitHub가 계산을 끝내야 나옴. main이 바뀐 직후에는 다시 계산함.
        if pr['state'] != 'open' or pr['draft'] or pr['mergeable'] is not None:
            break
        time.sleep(3)
        pr = api(f'pulls/{number}')
    if pr['state'] != 'open' or pr['draft']:
        return
    # 방금 바뀐 PR은 그 변경으로 실행된 확인이 맡음. 충돌이 난 PR과 fork PR에는 그런 실행이 없어서 여기서 봄.
    age = time.time() - datetime.datetime.fromisoformat(pr['updated_at'].replace('Z', '+00:00')).timestamp()
    if sweep and age < 120 and pr['mergeable'] is not False and (pr['head']['repo'] or {}).get('full_name') == REPO:
        return
    problems = list(find_problems(pr))
    print(f'#{number} 고칠 것 {len(problems)}개', *(text for _, text in problems), sep='\n- ')

    olds = marked(number)
    old = olds[-1] if olds else None
    marks = set(old['body'].splitlines()[0].split()) if old else set()
    if pr['mergeable'] is None and 'conflict' in marks:
        return  # 충돌이 풀렸는지 아직 모르므로 댓글을 그대로 둠.
    now = api(f'pulls/{number}')
    if any(now[key] != pr[key] for key in ('state', 'draft', 'title', 'body')) or any(now[key]['ref'] != pr[key]['ref'] or now[key]['sha'] != pr[key]['sha'] for key in ('head', 'base')):
        return  # 확인하는 사이에 PR이 바뀌었으면, 그 변경으로 실행된 확인이 댓글을 씀.
    for extra in olds[:-1]:  # 전에 겹쳐서 남은 댓글
        remove(extra)
    if not problems and not old:
        return
    kinds = sorted({kind for kind, _ in problems})
    lines = [f'{MARK} {" ".join(kinds)} -->']
    if problems:
        # 브랜치 이름은 PR을 올린 뒤에는 바꿀 수 없어서, 그것만 남았으면 고치라고 하지 않음.
        first = 'PR에서 고칠 곳을 찾았습니다. 고치면 이 댓글도 바뀝니다.' if kinds != ['branch'] else '이 PR에서 고칠 곳은 없습니다. 다음 브랜치부터 맞춰 주세요.'
        lines += [first, '', *(f'{i}. {text}' for i, (_, text) in enumerate(problems, 1))]
    else:
        lines.append('고칠 곳이 모두 해결됐습니다.')
    body = '\n'.join(lines)
    # 댓글을 고치면 메일이 가지 않아서, 새로운 문제가 생겼을 때는 새 댓글을 남기고 옛 댓글을 지움.
    if old and set(kinds) <= marks:
        if old['body'] != body:
            api(f'issues/comments/{old["id"]}', '-X', 'PATCH', '-f', f'body={body}')
        return
    api(f'issues/{number}/comments', '-f', f'body={body}')
    if old:
        remove(old)
    for extra in marked(number)[1:]:  # 같은 때에 실행된 확인도 댓글을 남겼으면 먼저 남긴 것만 둠.
        remove(extra)


def main(numbers):
    failed = False
    for number in numbers or [pr['number'] for pr in pulls('open') if not pr['draft']]:
        try:
            check(number, sweep=not numbers)
        except Exception as error:  # 한 PR을 확인하지 못해도 나머지는 확인함.
            failed = True
            print(f'#{number} 확인하지 못함: {error}')
    return failed


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
