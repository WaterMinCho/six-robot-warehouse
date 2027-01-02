import numpy as np
from scipy.spatial.transform import Rotation


def vec(v, keys='xyz'):
    return [getattr(v, k) for k in keys]


def matrix(p, q):
    a = np.eye(4)
    a[:3, :3] = Rotation.from_quat(q).as_matrix()
    a[:3, 3] = p
    return a


def pose(a):
    return a[:3, 3].tolist() + Rotation.from_matrix(a[:3, :3]).as_quat().tolist()


def tf_entry(t):
    return t.header.frame_id, matrix(vec(t.transform.translation), vec(t.transform.rotation, 'xyzw'))


def chain(tree, frame):
    a = np.eye(4)
    seen = set()
    while frame != 'base_footprint':
        if frame in seen:
            raise ValueError('TF cycle')
        seen.add(frame)
        frame, m = tree[frame]
        a = m @ a
    return a
