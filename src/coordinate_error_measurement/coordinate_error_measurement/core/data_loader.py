#!/usr/bin/env python3
"""
Rosbag数据加载核心模块
支持: PoseStamped, Odometry消息类型
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd
import sqlite3
import numpy as np


@dataclass
class PoseRecord:
    """单条位姿记录"""
    timestamp_sec: int
    timestamp_nsec: int
    timestamp_ns: int
    x: float
    y: float
    z: float
    qx: float = 0.0
    qy: float = 0.0
    qz: float = 0.0
    qw: float = 1.0


class RosbagLoader:
    """从rosbag2读取位姿数据"""

    def __init__(self, bag_path: str):
        self.bag_path = Path(bag_path)
        self.db_file = self._find_db_file()

    def _find_db_file(self) -> Path:
        if self.bag_path.is_file() and self.bag_path.suffix == '.db3':
            return self.bag_path
        db_files = sorted(self.bag_path.glob('*.db3'))
        if not db_files:
            raise FileNotFoundError(f'未找到rosbag数据库: {self.bag_path}')
        return db_files[0]

    def list_topics(self) -> list[tuple[str, str]]:
        """列出所有话题"""
        conn = sqlite3.connect(str(self.db_file))
        cursor = conn.cursor()
        cursor.execute('SELECT name, type FROM topics ORDER BY name')
        topics = cursor.fetchall()
        conn.close()
        return topics

    def _detect_msg_type(self, type_str: str) -> str:
        if 'PoseStamped' in type_str:
            return 'pose_stamped'
        elif 'Odometry' in type_str:
            return 'odometry'
        return 'unknown'

    def read_pose_topic(self, topic_name: str) -> pd.DataFrame:
        """
        读取位姿话题并返回DataFrame
        支持 PoseStamped 和 Odometry
        """
        try:
            from geometry_msgs.msg import PoseStamped
            from nav_msgs.msg import Odometry
            from rclpy.serialization import deserialize_message
        except ImportError as e:
            raise ImportError('需要ROS2环境') from e

        conn = sqlite3.connect(str(self.db_file))
        cursor = conn.cursor()

        cursor.execute('SELECT id, type FROM topics WHERE name = ?', (topic_name,))
        row = cursor.fetchone()
        if row is None:
            conn.close()
            raise ValueError(f'话题不存在: {topic_name}')

        topic_id, topic_type = row
        msg_type = self._detect_msg_type(topic_type)

        if msg_type == 'unknown':
            conn.close()
            raise ValueError(f'不支持的消息类型: {topic_type}')

        cursor.execute(
            'SELECT timestamp, data FROM messages WHERE topic_id = ? ORDER BY timestamp',
            (topic_id,),
        )

        records = []
        for _, raw in cursor:
            msg = deserialize_message(raw, PoseStamped if msg_type == 'pose_stamped' else Odometry)

            if msg_type == 'pose_stamped':
                pose = msg.pose
            else:
                pose = msg.pose.pose

            sec = int(msg.header.stamp.sec)
            nsec = int(msg.header.stamp.nanosec)
            ts_ns = sec * 1_000_000_000 + nsec

            records.append({
                'timestamp_sec': sec,
                'timestamp_nsec': nsec,
                'timestamp_ns': ts_ns,
                'x': float(pose.position.x),
                'y': float(pose.position.y),
                'z': float(pose.position.z),
                'qx': float(pose.orientation.x),
                'qy': float(pose.orientation.y),
                'qz': float(pose.orientation.z),
                'qw': float(pose.orientation.w),
            })

        conn.close()

        if not records:
            raise ValueError(f'话题 {topic_name} 没有消息')

        df = pd.DataFrame(records).drop_duplicates(subset='timestamp_ns', keep='first')
        return df.sort_values('timestamp_ns').reset_index(drop=True)


class CSVLoader:
    """从CSV文件加载位姿数据"""

    @staticmethod
    def load(csv_path: str) -> pd.DataFrame:
        df = pd.read_csv(csv_path)
        if 'timestamp_ns' not in df.columns:
            if 'timestamp_sec' in df.columns and 'timestamp_nsec' in df.columns:
                df['timestamp_ns'] = (
                    df['timestamp_sec'].astype(np.int64) * 1_000_000_000
                    + df['timestamp_nsec'].astype(np.int64)
                )
        df = df.sort_values('timestamp_ns').drop_duplicates(subset='timestamp_ns', keep='first')
        return df.reset_index(drop=True)

    @staticmethod
    def save(df: pd.DataFrame, output_path: str) -> Path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
        return path
