"""폴더째 들어온 다른 Git 저장소, 50MB가 넘는 파일, 충돌 표시를 찾음."""
import pathlib
import subprocess
import sys

MAX_MB = 50  # GitHub가 경고하는 크기. 100MB부터는 push가 막힘.


def find_problems():
    paths = subprocess.run(['git', 'config', '--file', '.gitmodules', '--get-regexp', r'\.path$'],
                           capture_output=True, text=True).stdout
    submodules = {line.split(' ', 1)[1] for line in paths.splitlines()}
    listed = subprocess.run(['git', 'ls-files', '--stage', '-z'], check=True, capture_output=True, text=True)
    for entry in listed.stdout.split('\0')[:-1]:
        info, name = entry.split('\t', 1)
        if info.startswith('160000'):
            if name not in submodules:
                yield name, 1, ('다른 Git 저장소가 폴더째 들어 있습니다. clone한 사람에게는 빈 폴더로 보입니다. '
                                f'git rm --cached {name} 을 실행하면 PC의 폴더는 남고 Git에서만 빠집니다. README에는 그 저장소의 주소를 적어 주세요.')
            continue
        path = pathlib.Path(name)
        if path.is_symlink() or not path.exists():
            continue
        size = path.stat().st_size / 1024 / 1024
        if size > MAX_MB:
            yield name, 1, (f'{size:.0f}MB 파일입니다. 머지하면 나중에 지워도 Git 기록에 남아서, 저장소를 clone할 때마다 같이 다운로드됩니다. '
                            'PR에서 이 파일을 빼고 스터디의 Hugging Face 조직(https://huggingface.co/six-robot-warehouse)에 올린 다음, '
                            'README에 링크를 적어 주세요.')
            continue
        for number, line in enumerate(path.read_bytes().split(b'\n'), 1):
            if line.startswith((b'<<<<<<< ', b'>>>>>>> ')):
                yield name, number, '충돌 표시가 남아 있습니다. 필요한 코드만 남기고 표시를 지워 주세요.'
                break


problems = list(find_problems())
for name, number, message in problems:
    print(f'::error file={name},line={number},title=기본 검사::{message}')
sys.exit(1 if problems else 0)
