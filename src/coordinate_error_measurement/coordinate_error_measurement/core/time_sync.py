#!/usr/bin/env python3
"""
时间同步核心模块
基于pandas merge_asof实现近邻时间匹配
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SyncResult:
    """同步结果"""
    estimated: pd.DataFrame
    reference: pd.DataFrame
    mean_dt_ms: float
    max_dt_ms: float
    matched_count: int


class TimeSynchronizer:
    """近邻时间同步"""

    def __init__(self, tolerance_ms: float = 50.0):
        self.tolerance_ns = int(tolerance_ms * 1e6)

    def sync(self, est_df: pd.DataFrame, ref_df: pd.DataFrame) -> SyncResult:
        """
        按时间戳近邻同步两组位姿数据
        
        Args:
            est_df: 估计位姿DataFrame，需包含 timestamp_ns 列
            ref_df: 参考位姿DataFrame，需包含 timestamp_ns 列
            
        Returns:
            SyncResult: 同步后的数据及统计信息
        """
        est = est_df.reset_index(drop=True).reset_index().rename(columns={'index': 'est_idx'})
        ref = ref_df.reset_index(drop=True).reset_index().rename(columns={'index': 'ref_idx'})

        pairs = pd.merge_asof(
            est[['est_idx', 'timestamp_ns']].rename(columns={'timestamp_ns': 'ts_est'}),
            ref[['ref_idx', 'timestamp_ns']].rename(columns={'timestamp_ns': 'ts_ref'}),
            left_on='ts_est',
            right_on='ts_ref',
            direction='nearest',
            tolerance=self.tolerance_ns,
        ).dropna(subset=['ref_idx'])

        if pairs.empty:
            raise ValueError(f'时间同步失败: 容差{self.tolerance_ns/1e6:.1f}ms内无匹配点')

        pairs['ref_idx'] = pairs['ref_idx'].astype(np.int64)
        est_sync = est.loc[pairs['est_idx']].copy().reset_index(drop=True)
        ref_sync = ref.loc[pairs['ref_idx']].copy().reset_index(drop=True)

        dt_ms = (est_sync['timestamp_ns'] - ref_sync['timestamp_ns']).abs() / 1e6
        est_sync['dt_ms'] = dt_ms
        ref_sync['dt_ms'] = dt_ms.to_numpy()

        est_sync = est_sync.drop(columns=['est_idx'], errors='ignore')
        ref_sync = ref_sync.drop(columns=['ref_idx'], errors='ignore')

        return SyncResult(
            estimated=est_sync,
            reference=ref_sync,
            mean_dt_ms=float(dt_ms.mean()),
            max_dt_ms=float(dt_ms.max()),
            matched_count=len(est_sync),
        )
