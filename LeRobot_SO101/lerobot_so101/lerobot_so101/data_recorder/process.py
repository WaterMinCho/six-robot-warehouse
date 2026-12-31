"""Reconstruct a causal dataset from MCAP, without copying RGB payloads."""

import argparse
import itertools
import json
import math
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import rosbag2_py as bag
from rclpy.serialization import deserialize_message

from .geometry import chain, pose, tf_entry, vec
from .storage import ARM, CAMS, CFG, DEFAULT_ROOT, TYPES, full, read, remaining, save, size, stamp

JOINTS = ARM + ['left_wheel_joint', 'right_wheel_joint']


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def messages(p):
    r = bag.SequentialReader()
    r.open(
        bag.StorageOptions(uri=str(p / 'rosbag'), storage_id='mcap'), bag.ConverterOptions('cdr', 'cdr')
    )
    with (p / 'events.jsonl').open() as events:
        for line in events:
            t, i, s, w, crc = json.loads(line)
            require(r.has_next(), (p, t, i, 'missing CDR'))
            topic, b, rb = r.read_next()
            require(full(t) == topic and zlib.crc32(b) == crc, (p, t, i, 'CRC/order'))
            require(t == 'tf_static' or s == rb, (p, t, i, 'timestamp mismatch'))
            yield t, i, s, w, deserialize_message(b, TYPES[t])
        require(not r.has_next(), 'Unindexed MCAP messages')


def prior(rows, now, ms, by=None):
    # Both source time and receive time must be in the past.
    cutoff = now - ms * 1_000_000
    received_by = now if by is None else by
    return next((r for r in reversed(rows) if r[1] <= received_by and cutoff <= r[0] <= now), None)


def joint_vector(m):
    lookup = {name: i for i, name in enumerate(m.name)}
    return [
        [
            float(a[lookup[k]])
            if k in lookup and lookup[k] < len(a) and math.isfinite(a[lookup[k]])
            else None
            for k in JOINTS
        ]
        for a in (m.position, m.velocity, m.effort)
    ]


def dump(path, items):
    with path.open('x') as f:
        for row in items:
            print(json.dumps(row, separators=(',', ':'), allow_nan=False), file=f)


def action(t, m, s, w):
    twist = t == 'cmd_vel'
    return {
        'commanded_action': vec(m.linear) + vec(m.angular) if twist else m.data,
        'action_type': 'Twist' if twist else 'joint_position_rad',
        'action_timestamp': s,
        'received_wall_ns': w,
        'timestamp_source': 'receive_sim_clock',
        'action_source': full(t),
        'action_valid': True,
        'reaction_delay_ns': None,
    }


def output_dir(p, hz, root):
    return root / 'processed' / (p.name if hz == CFG['rate_hz'] else f'{p.name}_{hz}Hz')


def process(p, hz=CFG['rate_hz'], root=None):
    md = read(p / 'metadata.json')
    require(md['termination_reason'] != 'open', 'Episode is still recording')
    out = output_dir(p, hz, root or p.parent.parent)
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Failed verification must not leave a partial episode at the public path.
    with TemporaryDirectory(dir=out.parent) as tmp:
        result = reconstruct(p, md, hz, Path(tmp))
        Path(tmp).rename(out)
    return result


class Episode:
    """Per-topic timelines for one recording. RGB stays in the original MCAP."""

    def __init__(self):
        self.images = defaultdict(list)
        self.infos = defaultdict(list)
        self.dynamic = defaultdict(list)
        self.static = {}
        self.joints = []
        self.odom = []
        self.commands = []
        self.predictions = []
        self.counts = Counter()


def reconstruct(p, md, hz, out):
    for d in ['observations', 'states', 'actions', 'annotations', 'transitions']:
        (out / d).mkdir()
    data = Episode()
    clock, boxes = [], {}
    for t, i, s, w, m in messages(p):
        data.counts[t] += 1
        if t == '/clock':
            clock.append(s)
        elif t == 'joint_states':
            data.joints.append((stamp(m.header.stamp), s, joint_vector(m)))
        elif t == 'odom':
            a, b = m.pose.pose, m.twist.twist
            data.odom.append(
                (
                    stamp(m.header.stamp),
                    s,
                    vec(a.position) + vec(a.orientation, 'xyzw') + vec(b.linear) + vec(b.angular),
                )
            )
        elif t in ('tf', 'tf_static'):
            for tr in m.transforms:
                if t == 'tf_static':
                    data.static[tr.child_frame_id] = tf_entry(tr)
                elif tr.child_frame_id != 'base_footprint':
                    data.dynamic[tr.child_frame_id].append((stamp(tr.header.stamp), s, tf_entry(tr)))
        elif t.startswith('camera/'):
            c, h, ts = t.split('/')[1], m.header, stamp(m.header.stamp)
            if t.endswith('image_raw'):
                require(
                    (m.width, m.height, m.encoding, len(m.data)) == (640, 480, 'rgb8', 921600),
                    'Expected 640x480 RGB8',
                )
                frame = {
                    'camera': c,
                    'topic': full(t),
                    'ordinal': i,
                    'timestamp': ts,
                    'received_sim_ns': s,
                    'received_wall_ns': w,
                    'frame_id': h.frame_id,
                    'encoding': m.encoding,
                    'crc32': zlib.crc32(m.data),
                }
                data.images[c].append((ts, s, frame))
            else:
                info = {
                    'timestamp': ts,
                    'frame_id': h.frame_id,
                    'K': list(m.k),
                    'D': list(m.d),
                    'P': list(m.p),
                    'ordinal': i,
                }
                data.infos[c].append((ts, s, info))
        elif t.endswith('/metrics'):
            data.predictions.append(json.loads(m.data) | {'recorder_sim_ns': s, 'recorder_wall_ns': w})
        elif t.endswith('/detections'):
            require(
                all(a.header == m.header and a.results for a in m.detections),
                'Invalid detection header or hypothesis',
            )
            boxes[t.split('/')[1], stamp(m.header.stamp)] = m
        elif t == 'cmd_vel' or t.endswith('cmd_pos'):
            data.commands.append(action(t, m, s, w))
    require(dict(data.counts) == read(p / 'summary.json')['topics'], 'Topic count mismatch')
    require(all(a <= b for a, b in itertools.pairwise(clock)), 'Simulation clock reversed')
    verify_predictions(data.predictions, boxes)
    dump(out / 'annotations/predictions.jsonl', data.predictions)
    dump(out / 'actions/commands.jsonl', data.commands)
    return resample(p, md, hz, out, data)


def verify_predictions(pred, boxes):
    for r in pred:
        key = (r['camera_id'], r['timestamp'])
        r['ros_array_matched'] = key in boxes and r['status'] != 'inference_error'
        if not r['ros_array_matched']:
            continue
        msg = boxes[key]
        require(
            msg.header.frame_id == r['frame_id'] and len(msg.detections) == len(r['predictions']),
            'Prediction header/count mismatch',
        )
        for det, b in zip(msg.detections, r['predictions']):
            hypothesis, box = det.results[0].hypothesis, det.bbox
            values = [hypothesis.score, *vec(box.center.position, 'xy'), box.size_x, box.size_y]
            require(
                hypothesis.class_id == b['class_id']
                and np.allclose(values, [b['score'], *b['center_pixel'], *b['bounding_box'][2:]]),
                'Prediction mismatch',
            )


def resample(p, md, hz, out, data):
    def transforms(t, by):
        recent = {
            k: row for k, rows in data.dynamic.items() if (row := prior(rows, t, CFG['tf_ms'], by))
        }
        tree = data.static | {k: row[2] for k, row in recent.items()}
        return tree, sorted({row[0] for row in recent.values()})

    def link(tree, name):
        try:
            return pose(chain(tree, name))
        except KeyError:
            return None

    frame_rows, cams = [], {}
    for c in CAMS:
        ts = [t for t, _, _ in data.images[c]]
        gaps = np.diff(ts)
        missed = sum(max(0, round(int(g) / CFG['camera_period_ns']) - 1) for g in gaps)
        for t, s, r in data.images[c]:
            tree, tt = transforms(t, s)
            x = link(tree, r['frame_id'])
            ci, j = (
                prior(data.infos[c], t, CFG['camera_info_ms'], s),
                prior(data.joints, t, CFG['joint_ms'], s),
            )
            r.update(
                extrinsic_base_xyzw=x,
                tcp_base_xyzw=link(tree, 'pbench_tcp'),
                tf_source_stamps_ns=tt,
                info=ci[2] if ci else None,
                joint_age_ns=t - j[0] if j else None,
                tf_valid=x is not None,
                info_valid=ci is not None,
            )
            frame_rows.append(r)
        cams[c] = {
            'frames': len(ts),
            'missed_estimate': missed,
            'duplicates': len(ts) - len(set(ts)),
            'reversed': int(sum(gaps < 0)),
            'sim_fps': (len(ts) - 1) * 1e9 / (ts[-1] - ts[0])
            if len(ts) > 1 and ts[-1] > ts[0]
            else None,
            'image_receive_failure': not ts,
        }
    dump(out / 'observations/frames.jsonl', frame_rows)
    ticks = list(range(md['start_time'], md['end_time'], round(1e9 / hz)))
    q, base, tcp, bundle, act = [], [], [], [], []
    for t in ticks:
        selected = [prior(data.images[c], t, CFG['image_ms']) for c in CAMS]
        times = [v[0] if v else None for v in selected]
        good = [v for v in times if v is not None]
        j, o = (prior(data.joints, t, CFG['joint_ms']), prior(data.odom, t, CFG['odom_ms']))
        q.append(j[2] if j else [[None] * len(JOINTS)] * 3)
        base.append(o[2] if o else [None] * 13)
        tcp.append(link(transforms(t, t)[0], 'pbench_tcp') or [None] * 7)
        ids = [
            i
            for i, b in enumerate(data.commands)
            if t - CFG['command_ms'] * 1e6 < b['action_timestamp'] <= t
        ]
        act.append(
            {
                't_ns': t,
                'command_indices': ids,
                'action_valid': bool(ids),
                'commanded_action': [data.commands[i] for i in ids] or None,
            }
        )
        bundle.append(
            {
                't_ns': t,
                'camera_stamps': times,
                'frame_ordinals': [v[2]['ordinal'] if v else None for v in selected],
                'image_valid': [bool(v) for v in selected],
                'image_age_ns': [t - x if x is not None else None for x in times],
                'camera_skew_ns': max(good) - min(good) if len(good) == 3 else None,
                'joint_age_ns': t - j[0] if j else None,
                'odom_age_ns': t - o[0] if o else None,
                'image_joint_delta_ns': [x - j[0] if j and x is not None else None for x in times],
                'observation_valid': all(
                    v and v[2]['tf_valid'] and v[2]['info_valid'] for v in selected
                ),
            }
        )
    q = np.asarray(q, float).reshape(-1, 3, 8)
    base = np.asarray(base, float).reshape(-1, 13)
    tcp = np.asarray(tcp, float).reshape(-1, 7)
    mask = np.isfinite(q)
    valid = mask[:, 0].all(1) & np.isfinite(base).all(1) & np.isfinite(tcp).all(1)
    np.savez_compressed(
        out / 'states/state.npz',
        timestamp_ns=np.asarray(ticks, np.int64),
        names=JOINTS,
        joint=q,
        joint_valid=mask,
        odom=base,
        odom_valid=np.isfinite(base),
        tcp=tcp,
        tcp_valid=np.isfinite(tcp),
        state_valid=valid,
    )
    dump(out / 'observations/index.jsonl', bundle)
    dump(out / 'actions/index.jsonl', act)
    dump(
        out / 'transitions/pairs.jsonl',
        [
            {
                'episode': p.name,
                'observation': i,
                'observed_state': i,
                'action': i,
                'next_observation': i + 1,
                'next_state': i + 1,
                'reward': None,
                'done': None,
                'action_valid': act[i]['action_valid'],
                'pair_valid': bool(
                    valid[i]
                    and valid[i + 1]
                    and bundle[i]['observation_valid']
                    and bundle[i + 1]['observation_valid']
                ),
                'action_conditioned': False,
            }
            for i in range(len(ticks) - 1)
        ],
    )
    result = {
        'episode': p.name,
        'scene': md['task_id'],
        'hz': hz,
        'counts': data.counts,
        'raw_bytes': size(p),
        'crc_verified': sum(data.counts.values()),
        'ros_arrays_checked': sum(r['ros_array_matched'] for r in data.predictions),
        'cameras': cams,
        'ticks': len(ticks),
        'state_valid': int(valid.sum()),
        'observation_valid': sum(x['observation_valid'] for x in bundle),
        'actions': len(data.commands),
        'action_valid': sum(a['action_valid'] for a in act),
        'transitions': max(0, len(ticks) - 1),
        'camera_tf_valid': sum(x['tf_valid'] for x in frame_rows),
        'info_valid': sum(x['info_valid'] for x in frame_rows),
        'joint_fields_valid': mask.all(2).sum(0).tolist(),
    }
    save(out / 'validation.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hz', type=int, default=CFG['rate_hz'], choices=[10, 20, 30])
    parser.add_argument('--episode')
    parser.add_argument('--output', type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    root = args.output.expanduser().resolve()
    if args.episode:
        suffix = args.episode.removeprefix('episode_')
        if (
            suffix == args.episode
            or not suffix.isdecimal()
            or not (root / 'raw' / args.episode / 'metadata.json').is_file()
        ):
            parser.error('Unknown episode')
    if not (root / 'raw').is_dir():
        parser.error('Missing raw directory')
    for p in sorted((root / 'raw').glob(args.episode or 'episode_*')):
        if remaining(root) < 10_000_000:
            raise RuntimeError('storage reserve')
        if (output_dir(p, args.hz, root) / 'validation.json').exists():
            continue
        if read(p / 'metadata.json')['termination_reason'] == 'open':
            continue
        x = process(p, args.hz)
        print(p.name, x['crc_verified'], x['state_valid'], x['ticks'], flush=True)
