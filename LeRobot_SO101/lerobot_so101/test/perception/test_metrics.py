import json
from types import SimpleNamespace
from unittest.mock import Mock

from lerobot_so101.flows.perception.metrics import observer_factory
from std_msgs.msg import Header


def test_disabled():
    node = Mock()
    node.declare_parameter.return_value.value = False
    assert observer_factory(node, 'hsv') is None
    node.create_publisher.assert_not_called()
    node.create_subscription.assert_not_called()


def test_replacement_empty_error_and_prediction():
    node = Mock()
    node.get_clock.return_value.now.return_value.nanoseconds = 456
    stream = observer_factory(node, 'hsv')('wrist')
    header = Header(frame_id='wrist_optical')
    header.stamp.nanosec = 123
    stream.receive()
    stream.begin(header, stream.receive())
    stream.error('missing CameraInfo')
    stream.begin(header, stream.receive())
    stream.complete(stream.infer(lambda _: [], None), 'fill', 0)
    stream.begin(header, stream.receive())
    box = SimpleNamespace(
        label='test_cube', x=100, y=5, width=25, height=25,
        center=(112.5, 17.5), score=1, metric='',
    )
    stream.complete(stream.infer(lambda _: [box], None), 'fill', 30)
    calls = node.create_publisher.return_value.publish.call_args_list
    error, empty, result = [json.loads(call.args[0].data) for call in calls]
    assert error['status'] == 'inference_error' and error['replaced'] == 1
    assert empty['status'] == 'empty_unverified' and empty['predictions'] == []
    assert result['status'] == 'predictions' and result['received_sim_ns'] == 456
    row, = result['predictions']
    assert row['score_type'] == 'pixel_fill' and row['score'] == 1
    assert row['center_pixel'] == [112.5, 17.5]
    assert row['timestamp'] == 123 and row['frame_id'] == 'wrist_optical'
