"""Stateless 4x4 scene-matrix helpers shared across rendering capabilities."""

import numpy as np

from modules.shared.src.compositor.taxonomy_compositor_vo import CameraState


def normalize(vector: np.ndarray) -> np.ndarray:
    """Return a unit vector for *vector*, raising on near-zero length."""
    length = float(np.linalg.norm(vector))
    if length <= 1e-9:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def look_at(camera: CameraState) -> np.ndarray:
    """Build a 4x4 view matrix placing the camera at *camera*."""
    position = np.array([camera.position.x, camera.position.y, camera.position.z], dtype=np.float32)
    target = np.array([camera.target.x, camera.target.y, camera.target.z], dtype=np.float32)
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = normalize(target - position)
    right = normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
    """Build a 4x4 perspective projection matrix for *camera* and *output_size*."""
    width, height = output_size
    aspect = width / height
    field_of_view = 2.0 * np.arctan(36.0 / (2.0 * camera.focal_length))
    focal = 1.0 / np.tan(field_of_view / 2.0)
    near = camera.near_clip
    far = camera.far_clip
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = focal / aspect
    matrix[1, 1] = focal
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2.0 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    return matrix


def translation(position: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 translation matrix from *position*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def scale(scale_vec: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 non-uniform scale matrix from *scale_vec*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale_vec
    return matrix


def rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 rotation matrix from Euler angles *rotation* (degrees, XYZ order)."""
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [
            [1, 0, 0, 0],
            [0, np.cos(rx), -np.sin(rx), 0],
            [0, np.sin(rx), np.cos(rx), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [
            [np.cos(ry), 0, np.sin(ry), 0],
            [0, 1, 0, 0],
            [-np.sin(ry), 0, np.cos(ry), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [
            [np.cos(rz), -np.sin(rz), 0, 0],
            [np.sin(rz), np.cos(rz), 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix
