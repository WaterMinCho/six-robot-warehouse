from collections import Counter
from queue import Queue
from types import SimpleNamespace

from rclpy.serialization import serialize_message
from rosgraph_msgs.msg import Clock

from lerobot_so101.data_recorder.recorder import Recorder


def test_clock_reversal_is_boundary():
    obj = SimpleNamespace(sim=10, active=True, seen=Counter(), reason=None, queue=Queue())
    Recorder.receive(obj, '/clock', serialize_message(Clock()))
    assert obj.reason == 'clock_reversed' and obj.queue.empty()


def test_missing_action_never_defaulted():
    from lerobot_so101.data_recorder.storage import TOPICS

    assert len([t for t in TOPICS if t.endswith('cmd_pos')]) == 6 and 'cmd_vel' in TOPICS
    assert not any('step_done' in t for t in TOPICS)
