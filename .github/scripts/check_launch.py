"""로봇마다 launch와 URDF에 오류가 없는지 확인함. Gazebo는 실행하지 않음."""
import pathlib
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

from ament_index_python.packages import PackageNotFoundError, get_package_share_directory


def run(*command):
    done = subprocess.run(command, capture_output=True, text=True)
    return done.returncode == 0, done.stderr + done.stdout


def reason(output):
    # 오류 내용이 ros2 launch는 마지막에 ' - 이름: 내용'으로, xacro는 첫 두 줄에 나옴.
    lines = [line for line in output.splitlines() if line.strip()]
    if 'InvalidLaunchFileError' in output:
        return next((line[3:] for line in lines
                     if line.startswith(' - ') and 'InvalidFrontend' not in line), '')
    return '\n'.join(line for line in lines[:2] if not line.startswith('when processing file'))


def comment(level, title, text, file='', line=1):
    # 이렇게 출력하면 PR의 Files changed에서 그 줄 밑에 보임.
    text = text.replace('%', '%25').replace('\n', '%0A')
    print(f'::{level} file={file},line={line},title={title}::{text}')


root = pathlib.Path(sys.argv[1])
failed = False
for package_xml in sorted(root.glob('*/*/package.xml')):
    package = ET.parse(package_xml).getroot().findtext('name').strip()
    share = pathlib.Path(get_package_share_directory(package))
    urdf = share / 'urdf/robot.urdf.xacro'
    for file in sorted(share.glob('launch/*.launch.*')):
        ok, output = run('ros2', 'launch', package, file.name, '--show-args')
        if ok:
            print('오류 없음', package, file.name)
            continue
        # URDF가 깨졌을 때는 launch 오류에 파일 이름이 없어서 xacro로 한 번 더 읽음.
        if urdf.exists():
            ok, again = run('xacro', str(urdf))
            if not ok and 'Undefined substitution argument' not in again:
                file, output = urdf, again
        print(output)
        source = package_xml.parent.relative_to(root) / file.relative_to(share)
        missing = re.search(r"[Pp]ackage '([^']+)' not found", output)
        if missing:
            # 검사 서버에 없는 패키지도 본인 PC에는 있을 수 있어서 막지 않음.
            comment('warning', f'{missing[1]} 패키지가 검사 서버에 없습니다',
                    '그래서 이 파일은 검사하지 못했습니다. 패키지 이름이 맞으면 본인 폴더의 package.xml에 '
                    f'<exec_depend>{missing[1]}</exec_depend>를 적어 주세요. rosdep이 아는 패키지면 rosdep install이 다른 PC에도 설치합니다. '
                    '따로 설치해야 하는 패키지는 본인 폴더의 README에 설치 방법을 적어 주세요.', source)
            continue
        failed = True
        lines = (re.findall(re.escape(file.name) + r'", line (\d+)', output)
                 or re.findall(r'line (\d+), column', output))
        comment('error', f'{file.name} 오류',
                f'{reason(output)}\n이대로 머지하면 여섯 대를 함께 실행할 때 이 로봇이 제외됩니다.', source, lines[-1] if lines else 1)

# 월드나 공용 모델에 오류가 있으면 아무도 실행할 수 없음.
for file in sorted([*root.glob('common/**/*.sdf'), *root.glob('common/**/model.config')]):
    try:
        ET.parse(file)
    except ET.ParseError as error:
        failed = True
        comment('error', f'{file.name} 오류', f'{error}\n이대로 머지하면 여섯 명 모두 월드를 실행할 수 없습니다.',
                file.relative_to(root), error.position[0])

# all.launch.py는 로봇마다 robot.launch.py를 실행함.
if not failed:
    everyone = pathlib.Path(get_package_share_directory('warehouse'), 'launch/all.launch.py')
    for robot in runpy.run_path(str(everyone))['ROBOTS']:
        try:
            found = pathlib.Path(get_package_share_directory(robot), 'launch/robot.launch.py').exists()
        except PackageNotFoundError:
            found = False
        if not found:
            failed = True
            comment('error', f'{robot} 패키지에 launch/robot.launch.py가 없습니다',
                    'all.launch.py가 이 경로의 파일을 실행합니다. 패키지나 파일 이름을 바꿨다면 원래 이름으로 되돌려 주세요.')
sys.exit(1 if failed else 0)
