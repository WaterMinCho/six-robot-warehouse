import os

from setuptools import find_packages, setup

package_name = 'forklift'


def copy_folder(root):
    # 하위 폴더까지 install로 복사함. 파일을 추가해도 여기는 고치지 않아도 됨.
    copied = []
    for folder, _, names in os.walk(root):
        paths = [os.path.join(folder, name) for name in names]
        # --symlink-install로 빌드한 뒤 지운 파일은 끊어진 링크로 남아서 제외함.
        paths = [path for path in paths if os.path.isfile(path)]
        copied.append((os.path.join('share', package_name, folder), paths))
    return copied


setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        *copy_folder('launch'),
        *copy_folder('urdf'),
        *copy_folder('meshes'),
        *copy_folder('config'),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TODO',
    maintainer_email='todo@todo.todo',
    description='선반에서 팔레트를 내려 트레일러에 싣는 지게차',
    license='Apache-2.0',
    entry_points={
        # 노드를 만들면 여기에 '실행파일 이름 = forklift.파일 이름:main'을 추가함.
        'console_scripts': ['battery = forklift.battery:main'],
    },
)
