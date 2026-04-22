#!/usr/bin/env python3
"""
配置加载模块
"""

from pathlib import Path
from typing import Optional

import yaml


class Config:
    """评估配置"""

    DEFAULTS = {
        'sync_tolerance_ms': 50.0,
        'min_samples': -1,        # -1: 全轨迹; >0: 最小样本数
        'output_dir': './output',
        'estimated_topic': '/lio/robo/odom',
        'reference_topic': '/camera/world_pose',
    }

    def __init__(self, data: dict):
        self._data = data
        # 填充默认值
        for k, v in self.DEFAULTS.items():
            if k not in self._data:
                self._data[k] = v

    @classmethod
    def from_yaml(cls, path: str) -> 'Config':
        with open(path, 'r') as f:
            data = yaml.safe_load(f)
        return cls(data)

    @classmethod
    def from_dir(cls, config_dir: str = '') -> Optional['Config']:
        if not config_dir:
            pkg_dir = Path(__file__).parent.parent.parent
            config_dir = pkg_dir / 'config'
        else:
            config_dir = Path(config_dir)

        cfg_file = config_dir / 'evaluation.yaml'
        if cfg_file.exists():
            return cls.from_yaml(str(cfg_file))
        return None

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    @property
    def sync_tolerance_ms(self) -> float:
        return self._data['sync_tolerance_ms']

    @property
    def min_samples(self) -> int:
        return self._data['min_samples']

    @property
    def output_dir(self) -> str:
        return self._data['output_dir']

    @property
    def estimated_topic(self) -> str:
        return self._data['estimated_topic']

    @property
    def reference_topic(self) -> str:
        return self._data['reference_topic']

    @property
    def bag_path(self) -> str:
        return self._data.get('bag_path', '')

    @property
    def estimated_csv(self) -> str:
        return self._data.get('estimated_csv', '')

    @property
    def reference_csv(self) -> str:
        return self._data.get('reference_csv', '')
