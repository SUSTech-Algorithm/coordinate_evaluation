#!/usr/bin/env python3
"""
可视化核心模块

功能：
- 轨迹对比图（2D/3D）
- 误差曲线
- 误差直方图
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np


class Plotter:
    """轨迹绘图器"""

    def __init__(self, output_dir: str = '.'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def plot_comparison(
        self,
        est_aligned: np.ndarray,
        ref_points: np.ndarray,
        ape: np.ndarray,
        title: str = 'Trajectory Comparison',
        show: bool = False,
    ) -> Path:
        """绘制完整对比图（4子图）"""
        fig = plt.figure(figsize=(14, 10))

        # XY平面
        ax1 = fig.add_subplot(2, 2, 1)
        ax1.plot(est_aligned[:, 0], est_aligned[:, 1], 'b-', label='Estimated', alpha=0.8)
        ax1.plot(ref_points[:, 0], ref_points[:, 1], 'r-', label='Reference', alpha=0.8)
        ax1.set_title('XY Plane')
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.axis('equal')
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        # APE曲线
        ax2 = fig.add_subplot(2, 2, 2)
        ax2.plot(ape, 'k-', linewidth=1.2)
        ax2.set_title('APE per Frame')
        ax2.set_xlabel('Frame')
        ax2.set_ylabel('APE (m)')
        ax2.grid(True, alpha=0.3)

        # APE直方图
        ax3 = fig.add_subplot(2, 2, 3)
        ax3.hist(ape, bins=30, color='steelblue', alpha=0.85)
        ax3.set_title('APE Histogram')
        ax3.set_xlabel('APE (m)')
        ax3.set_ylabel('Count')
        ax3.grid(True, alpha=0.3)

        # 3D轨迹
        ax4 = fig.add_subplot(2, 2, 4, projection='3d')
        ax4.plot(est_aligned[:, 0], est_aligned[:, 1], est_aligned[:, 2], 'b-', label='Estimated')
        ax4.plot(ref_points[:, 0], ref_points[:, 1], ref_points[:, 2], 'r-', label='Reference')
        ax4.set_title('3D Trajectory')
        ax4.set_xlabel('X')
        ax4.set_ylabel('Y')
        ax4.set_zlabel('Z')
        ax4.legend()

        fig.suptitle(title)
        fig.tight_layout()

        out_path = self.output_dir / 'trajectory_comparison.png'
        fig.savefig(out_path, dpi=220, bbox_inches='tight')
        if show:
            plt.show()
        plt.close(fig)
        return out_path

    def plot_3d(
        self,
        est_aligned: np.ndarray,
        ref_points: np.ndarray,
        title: str = '3D Trajectory',
        show: bool = False,
    ) -> Path:
        """绘制3D轨迹"""
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection='3d')
        ax.plot(est_aligned[:, 0], est_aligned[:, 1], est_aligned[:, 2], 'b-', label='Estimated', linewidth=2)
        ax.plot(ref_points[:, 0], ref_points[:, 1], ref_points[:, 2], 'r-', label='Reference', linewidth=2)
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel('Z (m)')
        ax.set_title(title)
        ax.legend()

        out_path = self.output_dir / 'trajectory_3d.png'
        fig.savefig(out_path, dpi=220, bbox_inches='tight')
        if show:
            plt.show()
        plt.close(fig)
        return out_path

    def plot_error_over_time(
        self,
        timestamps: np.ndarray,
        ape: np.ndarray,
        title: str = 'APE over Time',
        show: bool = False,
    ) -> Path:
        """绘制误差随时间变化"""
        fig, ax = plt.subplots(figsize=(12, 4))
        times = (timestamps - timestamps[0]) / 1e9
        ax.plot(times, ape, 'k-', linewidth=1.2)
        ax.set_xlabel('Time (s)')
        ax.set_ylabel('APE (m)')
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

        out_path = self.output_dir / 'ape_over_time.png'
        fig.savefig(out_path, dpi=220, bbox_inches='tight')
        if show:
            plt.show()
        plt.close(fig)
        return out_path
