#!/usr/bin/env python3
"""
刚体对齐核心模块
基于Umeyama/SVD算法实现SE(3)对齐
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
import yaml
from pathlib import Path


@dataclass
class AlignmentResult:
    """对齐结果"""
    rotation: np.ndarray  # 3x3 旋转矩阵
    translation: np.ndarray  # 3, 平移向量
    t_align: np.ndarray  # 4x4 齐次变换矩阵


@dataclass
class ExtrinsicTransform:
    """外参变换"""
    translation: np.ndarray
    rotation: np.ndarray  # 3x3 旋转矩阵

    def apply_to_positions(self, positions: np.ndarray) -> np.ndarray:
        """应用外参变换到位置"""
        return self.rotation @ positions.T + self.translation[:, np.newaxis]


class UmeyamaAligner:
    """SVD刚体对齐（不含尺度）"""

    @staticmethod
    def solve(est_points: np.ndarray, ref_points: np.ndarray) -> AlignmentResult:
        """
        使用SVD求解刚体对齐: p_ref ≈ R @ p_est + t
        
        Args:
            est_points: 估计点集 (N, 3)
            ref_points: 参考点集 (N, 3)
            
        Returns:
            AlignmentResult: 对齐参数
        """
        if est_points.shape != ref_points.shape or est_points.shape[0] < 3:
            raise ValueError('点集需同形状且N>=3')

        mu_est = np.mean(est_points, axis=0)
        mu_ref = np.mean(ref_points, axis=0)
        q_est = est_points - mu_est
        q_ref = ref_points - mu_ref

        h = (q_est.T @ q_ref) / float(est_points.shape[0])
        u, _, vt = np.linalg.svd(h)
        v = vt.T

        s = np.eye(3)
        if np.linalg.det(v @ u.T) < 0.0:
            s[-1, -1] = -1.0
        r = v @ s @ u.T
        t = mu_ref - r @ mu_est

        t_align = np.eye(4)
        t_align[:3, :3] = r
        t_align[:3, 3] = t
        return AlignmentResult(rotation=r, translation=t, t_align=t_align)

    @staticmethod
    def align_points(est_points: np.ndarray, result: AlignmentResult) -> np.ndarray:
        """应用对齐变换"""
        return (result.rotation @ est_points.T).T + result.translation


class ExtrinsicCorrector:
    """外参补偿（手动模式）"""

    def __init__(self, config_path: Optional[str] = None):
        self.enabled = False
        self.transform: Optional[ExtrinsicTransform] = None

        if config_path:
            self._load(config_path)

    def _load(self, config_path: str):
        cfg_path = Path(config_path)
        if not cfg_path.exists():
            raise FileNotFoundError(f'外参文件不存在: {cfg_path}')

        with cfg_path.open('r', encoding='utf-8') as f:
            cfg = yaml.safe_load(f) or {}

        required = ['translation', 'quaternion_xyzw']
        missing = [k for k in required if k not in cfg]
        if missing:
            raise ValueError(f'外参缺少字段: {missing}')

        self.enabled = True
        trans = np.asarray(cfg['translation'], dtype=float).reshape(3)
        quat = np.asarray(cfg['quaternion_xyzw'], dtype=float).reshape(4)

        from scipy.spatial.transform import Rotation
        r = Rotation.from_quat(quat)
        self.transform = ExtrinsicTransform(translation=trans, rotation=r.as_matrix())

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        """应用外参补偿"""
        if not self.enabled or self.transform is None:
            return df.copy()

        out = df.copy()
        pos = out[['x', 'y', 'z']].to_numpy(dtype=float).T
        pos_comp = self.transform.apply_to_positions(pos).T
        out[['x', 'y', 'z']] = pos_comp
        return out


class AutoExtrinsicEstimator:
    """自动外参估计模式"""

    def __init__(self, init_min_samples: int = 50, init_min_motion: float = 0.5):
        self.init_min_samples = init_min_samples
        self.init_min_motion = init_min_motion

    def find_init_index(self, est_positions: np.ndarray) -> int:
        """寻找满足空间激励的初始化索引"""
        n = est_positions.shape[0]
        if n < self.init_min_samples:
            raise ValueError(f'样本不足: {n} < {self.init_min_samples}')

        p0 = est_positions[0]
        for i in range(self.init_min_samples - 1, n):
            motion = np.linalg.norm(est_positions[i] - p0)
            if motion > self.init_min_motion:
                return i
        raise ValueError(
            f'空间激励不足: 需要>{self.init_min_motion}m, 当前最大={np.max(np.linalg.norm(est_positions - p0, axis=1)):.3f}m'
        )

    def estimate(self, est_positions: np.ndarray, ref_positions: np.ndarray) -> AlignmentResult:
        """使用初始化段估计对齐参数"""
        init_idx = self.find_init_index(est_positions)
        return UmeyamaAligner.solve(est_positions[:init_idx+1], ref_positions[:init_idx+1])
