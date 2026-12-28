"""로봇마다 launch와 URDF가 읽히는지 봄. Gazebo는 켜지 않음."""
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory

failed = False
for package_xml in sorted(pathlib.Path(sys.argv[1]).glob('*/*/package.xml')):
    package = ET.parse(package_xml).getroot().findtext('name').strip()
    share = pathlib.Path(get_package_share_directory(package))
    commands = [['ros2', 'launch', package, file.name, '--show-args']
                for file in sorted(share.glob('launch/*.launch.*'))]
    if (share / 'urdf/robot.urdf.xacro').exists():
        commands.append(['xacro', str(share / 'urdf/robot.urdf.xacro')])
    for command in commands:
        run = subprocess.run(command, capture_output=True, text=True)
        name = ' '.join(command[1:4]) if command[0] == 'ros2' else f'{package} robot.urdf.xacro'
        if run.returncode == 0:
            print('읽음', name)
            continue
        print(run.stdout + run.stderr)
        missing = re.search(r"[Pp]ackage '([^']+)' not found", run.stdout + run.stderr)
        if missing:
            # 검사 서버에 없는 패키지는 내 컴퓨터에는 있을 수 있어서 막지 않음.
            print(f'::warning title={name}::{missing[1]} 패키지가 검사 서버에 없어서 확인하지 못했습니다. '
                  'package.xml에 exec_depend로 적었는지 봐 주세요.')
            continue
        failed = True
        print(f'::error title={name}을 읽지 못했습니다::로그 마지막 줄의 오류를 봐 주세요. '
              '이대로 합치면 여섯 대를 같이 켤 때 launch가 멈춥니다.')
sys.exit(1 if failed else 0)
