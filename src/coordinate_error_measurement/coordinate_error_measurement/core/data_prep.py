#!/usr/bin/env python3
"""
数据准备核心模块

功能：
- 从rosbag/CSV读取位姿数据
- 时间同步
- 数据清洗
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from .data_loader import RosbagLoader, CSVLoader
from .time_sync import TimeSynchronizer
from .alignment import ExtrinsicCorrector


@dataclass
class PreparedData:
    """准备好的数据"""
    estimated: pd.DataFrame
    reference: pd.DataFrame
    sync_stats: dict


class DataPrepPipeline:
    """数据准备流水线"""

    def __init__(
        self,
        bag_path: Optional[str] = None,
        est_csv: Optional[str] = None,
        ref_csv: Optional[str] = None,
        estimated_topic: str = '/estimated_pose',
        reference_topic: str = '/reference_pose',
        sync_tolerance_ms: float = 50.0,
        extrinsic_config: str = '',
    ):
        self.bag_path = bag_path
        self.est_csv = est_csv
        self.ref_csv = ref_csv
        self.estimated_topic = estimated_topic
        self.reference_topic = reference_topic
        self.sync_tolerance_ms = sync_tolerance_ms
        self.extrinsic_config = extrinsic_config
        self.loader: Optional[RosbagLoader] = RosbagLoader(bag_path) if bag_path else None

    @staticmethod
    def from_rosbag(
        bag_path: str,
        estimated_topic: str = '/estimated_pose',
        reference_topic: str = '/reference_pose',
        sync_tolerance_ms: float = 50.0,
        extrinsic_config: str = '',
    ) -> 'DataPrepPipeline':
        return DataPrepPipeline(
            bag_path=bag_path,
            estimated_topic=estimated_topic,
            reference_topic=reference_topic,
            sync_tolerance_ms=sync_tolerance_ms,
            extrinsic_config=extrinsic_config,
        )

    @staticmethod
    def from_csv(
        est_csv: str,
        ref_csv: str,
        sync_tolerance_ms: float = 50.0,
        extrinsic_config: str = '',
    ) -> 'DataPrepPipeline':
        return DataPrepPipeline(
            est_csv=est_csv,
            ref_csv=ref_csv,
            sync_tolerance_ms=sync_tolerance_ms,
            extrinsic_config=extrinsic_config,
        )

    def load(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        if self.loader:
            est = self.loader.read_pose_topic(self.estimated_topic)
            ref = self.loader.read_pose_topic(self.reference_topic)
        else:
            est = CSVLoader.load(self.est_csv)
            ref = CSVLoader.load(self.ref_csv)
        return est, ref

    def sync(self, est: pd.DataFrame, ref: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        sync = TimeSynchronizer(self.sync_tolerance_ms)
        result = sync.sync(est, ref)
        return result.estimated, result.reference

    def apply_extrinsic(self, est: pd.DataFrame) -> pd.DataFrame:
        if not self.extrinsic_config:
            return est
        corrector = ExtrinsicCorrector(self.extrinsic_config)
        return corrector.apply(est)

    def run(self) -> PreparedData:
        est, ref = self.load()
        est_sync, ref_sync = self.sync(est, ref)
        est_comp = self.apply_extrinsic(est_sync)
        return PreparedData(
            estimated=est_comp,
            reference=ref_sync,
            sync_stats={'matched': len(est_sync)},
        )


def list_bag_topics(bag_path: str) -> list[tuple[str, str]]:
    return RosbagLoader(bag_path).list_topics()
