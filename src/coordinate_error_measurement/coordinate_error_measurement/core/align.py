#!/usr/bin/env python3
"""
轨迹对齐与误差估计核心模块

功能：
- Umeyama刚体对齐（直接用全轨迹估计R,t）
- APE计算
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .alignment import UmeyamaAligner
from .error_metrics import ErrorMetrics


@dataclass
class AlignmentResult:
    """对齐结果"""
    rotation: np.ndarray
    translation: np.ndarray
    t_align: np.ndarray


@dataclass
class ErrorResult:
    """误差结果"""
    ape: np.ndarray
    mean: float
    median: float
    rms: float
    max: float
    min: float
    p95: float
    aligned_positions: np.ndarray


class AlignmentPipeline:
    """轨迹对齐流水线"""

    def __init__(self, min_samples: int = 10):
        self.min_samples = min_samples

    def align(self, est_positions: np.ndarray, ref_positions: np.ndarray) -> AlignmentResult:
        """用全轨迹或前min_samples帧估计R,t"""
        if self.min_samples > 0 and est_positions.shape[0] < self.min_samples:
            raise ValueError(f'样本不足: {est_positions.shape[0]} < {self.min_samples}')

        n = self.min_samples if self.min_samples > 0 else est_positions.shape[0]
        result = UmeyamaAligner.solve(est_positions[:n], ref_positions[:n])
        return AlignmentResult(
            rotation=result.rotation,
            translation=result.translation,
            t_align=result.t_align,
        )

    def compute_error(
        self,
        est_aligned: np.ndarray,
        ref_positions: np.ndarray,
    ) -> ErrorResult:
        ape = ErrorMetrics.compute_ape(est_aligned, ref_positions)
        stats = ErrorMetrics.statistics(ape)
        return ErrorResult(
            ape=ape,
            mean=stats.mean,
            median=stats.median,
            rms=stats.rms,
            max=stats.max,
            min=stats.min,
            p95=stats.p95,
            aligned_positions=est_aligned,
        )

    def run(self, est_df: pd.DataFrame, ref_df: pd.DataFrame) -> tuple[AlignmentResult, ErrorResult]:
        est_pos = est_df[['x', 'y', 'z']].to_numpy(dtype=float)
        ref_pos = ref_df[['x', 'y', 'z']].to_numpy(dtype=float)

        align_result = self.align(est_pos, ref_pos)
        est_aligned = UmeyamaAligner.align_points(est_pos, align_result)
        error_result = self.compute_error(est_aligned, ref_pos)

        return align_result, error_result