"""Regression tests for the model and delayed GUI startup, without a Gazebo server."""
import json
import runpy
import unittest
from unittest.mock import Mock, patch

from ament_index_python.packages import get_package_share_path
from launch import LaunchContext

from lerobot_so101 import ready_gui
from lerobot_so101.spawn_pose import SpawnPose, initial_pose


class StartupTest(unittest.TestCase):
    def test_home_angles(self):
        self.assertEqual(initial_pose(), {
            'shoulder_pan': 0.0, 'shoulder_lift': -0.8, 'elbow_flex': 0.6,
            'wrist_flex': 1.35, 'wrist_roll': 0.0, 'gripper': 0.35,
        })

    @patch('xacro.process_file')
    def test_invalid_home_angles(self, model):
        joints = ''.join(
            f'<joint name="j{i}" type="revolute"><limit lower="-1" upper="1"/></joint>'
            for i in range(6))
        for invalid in ('nan', '1.01', '-1.01'):
            plugins = ''.join(
                f'<plugin><joint_name>j{i}</joint_name>'
                f'<initial_position>{invalid if i == 0 else 0}</initial_position></plugin>'
                for i in range(6))
            model.return_value.toxml.return_value = (
                f'<robot>{joints}<gazebo>{plugins}</gazebo></robot>')
            with self.assertRaises(ValueError):
                initial_pose()

    def test_reset_checks_every_joint_before_moving_any(self):
        plugin = SpawnPose()
        first, missing = Mock(), Mock()
        missing.valid.return_value = False
        plugin.targets = [(first, 0.6), (missing, 0.35)]
        with self.assertRaises(RuntimeError):
            plugin.reset(None, None)
        first.reset_position.assert_not_called()

    @patch('lerobot_so101.ready_gui.subprocess.check_output')
    def test_joint_message(self, read):
        read.return_value = json.dumps({'joint': [
            {'name': 'robot::wrist_roll', 'axis1': {}},
            {'name': 'robot::elbow_flex', 'axis1': {'position': 0.6}},
            {'name': 'fixed'},
        ]})
        self.assertEqual(ready_gui.read_positions(), {'wrist_roll': 0.0, 'elbow_flex': 0.6})
        read.return_value = 'invalid'
        self.assertEqual(ready_gui.read_positions(), {})

    @patch('lerobot_so101.ready_gui.time.sleep')
    def test_requires_two_consecutive_samples_strictly_inside_tolerance(self, sleep):
        near = {'joint': 0.049}
        read = Mock(side_effect=[near, {}, near, {'joint': -0.05}, near, near])
        self.assertTrue(ready_gui.wait_for_pose({'joint': 0.0}, read))
        self.assertEqual(read.call_count, 6)
        self.assertEqual(sleep.call_count, 5)
        sleep.assert_called_with(0.45)

    def test_timeout_stops_polling(self):
        read = Mock()
        self.assertFalse(ready_gui.wait_for_pose({'joint': 0.0}, read, timeout=0))
        read.assert_not_called()

    @patch('lerobot_so101.ready_gui.os.execvp')
    @patch('lerobot_so101.ready_gui.wait_for_pose')
    def test_gui_only_starts_after_ready(self, wait, execute):
        with patch('sys.argv', ['so101_ready_gui']):
            wait.return_value = False
            self.assertEqual(ready_gui.main(), 1)
            execute.assert_not_called()
            wait.return_value = True
            ready_gui.main()
            execute.assert_called_once_with('gz', ['gz', 'sim', '-g', '--render-engine-gui', 'ogre2'])

    def test_launch_guards(self):
        folder = get_package_share_path('lerobot_so101') / 'launch'
        start = runpy.run_path(str(folder / 'warehouse.launch.py'))['start']
        gui = runpy.run_path(str(folder / 'robot.launch.py'))['start_gui']
        context = LaunchContext()
        for robots in ('none', 'lerobot_so101,lerobot_so101'):
            context.launch_configurations['robots'] = robots
            with self.assertRaises(RuntimeError):
                start(context)
        for flags in ('-s', '-r', '-s -r -g'):
            context.launch_configurations['gz_flags'] = flags
            with self.assertRaises(RuntimeError):
                gui(context)
