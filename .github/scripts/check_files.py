"""합친 뒤에 되돌리기 어렵거나 모두의 폴더를 깨뜨리는 파일을 찾음."""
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
                yield name, 1, ('다른 저장소의 폴더가 통째로 들어 있습니다. 받는 사람에게는 빈 폴더로 보입니다. '
                                f'git rm --cached {name} 로 빼고, 받는 주소를 README에 적어 주세요.')
            continue
        path = pathlib.Path(name)
        if path.is_symlink() or not path.exists():
            continue
        size = path.stat().st_size / 1024 / 1024
        if size > MAX_MB:
            yield name, 1, (f'{size:.0f}MB 파일입니다. 합치면 지워도 기록에 남아서 저장소를 받는 사람이 모두 받게 됩니다. '
                            '드라이브에 두고 README에 주소를 적어 주세요.')
            continue
        for number, line in enumerate(path.read_bytes().split(b'\n'), 1):
            if line.startswith((b'<<<<<<< ', b'>>>>>>> ')):
                yield name, number, '충돌 표시가 남아 있습니다. 둘 중 쓸 내용만 남기고 표시를 지워 주세요.'
                break


problems = list(find_problems())
for name, number, message in problems:
    print(f'::error file={name},line={number},title=기본 검사::{message}')
sys.exit(1 if problems else 0)
