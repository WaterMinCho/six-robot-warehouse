"""로봇마다 launch와 URDF가 읽히는지 봄. Gazebo는 켜지 않음."""
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory


def reason(output):
    # ros2 launch는 마지막에 ' - 이름: 내용'으로 모아 찍고, xacro는 첫 두 줄에 찍음.
    lines = [line for line in output.splitlines() if line.strip()]
    if 'InvalidLaunchFileError' in output:
        return next((line[3:] for line in lines
                     if line.startswith(' - ') and 'InvalidFrontend' not in line), '')
    return '\n'.join(line for line in lines[:2] if not line.startswith('when processing file'))


def comment(level, title, text, file='', line=1):
    # 이렇게 찍으면 PR의 Files changed에서 그 줄 밑에 보임.
    text = text.replace('%', '%25').replace('\n', '%0A')
    print(f'::{level} file={file},line={line},title={title}::{text}')


root = pathlib.Path(sys.argv[1])
failed = False
for package_xml in sorted(root.glob('*/*/package.xml')):
    package = ET.parse(package_xml).getroot().findtext('name').strip()
    share = pathlib.Path(get_package_share_directory(package))
    commands = [(file, ['ros2', 'launch', package, file.name, '--show-args'])
                for file in sorted(share.glob('launch/*.launch.*'))]
    if (share / 'urdf/robot.urdf.xacro').exists():
        commands.append((share / 'urdf/robot.urdf.xacro', ['xacro', str(share / 'urdf/robot.urdf.xacro')]))
    for file, command in commands:
        run = subprocess.run(command, capture_output=True, text=True)
        if run.returncode == 0:
            print('읽음', package, file.name)
            continue
        output = run.stderr + run.stdout
        print(output)
        source = package_xml.parent.relative_to(root) / file.relative_to(share)
        missing = re.search(r"[Pp]ackage '([^']+)' not found", output)
        if missing:
            # 검사 서버에 없는 패키지는 내 컴퓨터에는 있을 수 있어서 막지 않음.
            comment('warning', f'{missing[1]} 패키지가 검사 서버에 없습니다',
                    f'그래서 {file.name} 확인을 건너뛰었습니다. 이대로 합칠 수 있습니다. '
                    'package.xml에 exec_depend로 적어 두면 다른 분도 rosdep으로 설치할 수 있습니다.', source)
            continue
        failed = True
        lines = (re.findall(re.escape(file.name) + r'", line (\d+)', output)
                 or re.findall(r'line (\d+), column', output))
        comment('error', f'{file.name} 읽기 실패',
                f'{reason(output)}\n이대로 합치면 여섯 대를 같이 켤 때 launch가 멈춥니다.', source, lines[-1] if lines else 1)
sys.exit(1 if failed else 0)
