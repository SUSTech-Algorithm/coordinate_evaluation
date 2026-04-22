#!/usr/bin/env python3
"""
误差评估核心模块
计算APE等指标
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class ErrorStatistics:
    """误差统计结果"""
    mean: float
    median: float
    rms: float
    max: float
    min: float
    p95: float


class ErrorMetrics:
    """误差计算工具"""

    @staticmethod
    def compute_ape(est_aligned: np.ndarray, ref_points: np.ndarray) -> np.ndarray:
        """计算绝对位置误差(APE)"""
        return np.linalg.norm(ref_points - est_aligned, axis=1)

    @staticmethod
    def compute_translation_error(est_df: pd.DataFrame, ref_df: pd.DataFrame) -> pd.DataFrame:
        """计算每帧的平移误差"""
        err = pd.DataFrame()
        err['timestamp_sec'] = est_df['timestamp_sec']
        err['timestamp_nsec'] = est_df['timestamp_nsec']
        if 'timestamp_ns' in est_df.columns:
            err['timestamp_ns'] = est_df['timestamp_ns']

        err['dx'] = est_df['x'] - ref_df['x']
        err['dy'] = est_df['y'] - ref_df['y']
        err['dz'] = est_df['z'] - ref_df['z']
        err['error_norm'] = np.sqrt(err['dx']**2 + err['dy']**2 + err['dz']**2)
        return err

    @staticmethod
    def statistics(ape: np.ndarray) -> ErrorStatistics:
        """计算误差统计"""
        return ErrorStatistics(
            mean=float(np.mean(ape)),
            median=float(np.median(ape)),
            rms=float(np.sqrt(np.mean(ape**2))),
            max=float(np.max(ape)),
            min=float(np.min(ape)),
            p95=float(np.percentile(ape, 95)),
        )

    @staticmethod
    def print_report(ape: np.ndarray, label: str = 'APE'):
        """打印误差报告"""
        stats = ErrorMetrics.statistics(ape)
        print(f'\n{label}统计:')
        print(f'  mean:   {stats.mean:.6f} m')
        print(f'  median: {stats.median:.6f} m')
        print(f'  rms:    {stats.rms:.6f} m')
        print(f'  max:    {stats.max:.6f} m')
        print(f'  min:    {stats.min:.6f} m')
        print(f'  p95:    {stats.p95:.6f} m')
        return stats


class ErrorExporter:
    """误差结果导出"""

    @staticmethod
    def to_csv(result_df: pd.DataFrame, output_path: str) -> Path:
        """导出误差CSV"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(path, index=False)
        return path

    @staticmethod
    def save_alignment_matrix(t_align: np.ndarray, output_path: str) -> Path:
        """保存对齐变换矩阵"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, t_align)
        return path
