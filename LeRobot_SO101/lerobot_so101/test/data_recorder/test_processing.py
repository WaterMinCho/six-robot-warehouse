from types import SimpleNamespace

from std_msgs.msg import Float64

from lerobot_so101.data_recorder.process import action, joint_vector, prior


def test_causal_join():
    assert prior([(9, 9, 'ok'), (10, 11, 'late'), (11, 9, 'future')], 10, 2)[2] == 'ok'
    assert prior([(1, 1, 'old')], 2_000_002, 2) is None
    assert prior([], 0, 5) is None


def test_missing_and_reordered():
    state = SimpleNamespace(
        name=['gripper', 'shoulder_pan'], position=[0.12, 0.9], velocity=[], effort=[float('nan')]
    )
    p, v, e = joint_vector(state)
    assert p[0] == 0.9 and p[5] == 0.12 and p[-1] is None
    assert all(x is None for x in v + e)


def test_timestamp_source_without_publishing():
    row = action('arm/gripper/cmd_pos', Float64(data=0.0), 101, 202)
    assert row['action_timestamp'] == 101 and row['action_valid'] and row['commanded_action'] == 0
    assert row['timestamp_source'] == 'receive_sim_clock' and row['reaction_delay_ns'] is None


def test_failed_verification_can_be_retried(tmp_path):
    from unittest.mock import patch

    import pytest

    from lerobot_so101.data_recorder.process import process

    raw = tmp_path / 'raw/episode_000001'
    raw.mkdir(parents=True)
    (raw / 'metadata.json').write_text('{"termination_reason":"window_end"}')
    (raw / 'summary.json').write_text('{"topics":{"tf":1}}')
    with (
        patch('lerobot_so101.data_recorder.process.messages', return_value=[]),
        pytest.raises(ValueError, match='Topic count'),
    ):
        process(raw)
    assert not (tmp_path / 'processed' / raw.name).exists()
