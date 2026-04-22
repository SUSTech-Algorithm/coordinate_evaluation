#!/usr/bin/env python3
"""
CSV轨迹评估主程序
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from ..core import DataPrepPipeline, AlignmentPipeline, Plotter, Config


def parse_args():
    p = argparse.ArgumentParser(description='CSV轨迹评估')
    p.add_argument('estimated_csv', nargs='?', help='估计位姿CSV（覆盖配置）')
    p.add_argument('reference_csv', nargs='?', help='参考位姿CSV（覆盖配置）')
    p.add_argument('-c', '--config', help='配置文件路径')
    p.add_argument('--tolerance', type=float, help='同步容差ms（默认: 50）')
    p.add_argument('--min-samples', type=int, help='对齐样本数，-1=全轨迹（默认: -1）')
    p.add_argument('-o', '--output-dir', help='输出目录')
    p.add_argument('--show-plot', action='store_true')
    return p.parse_args()


def main():
    args = parse_args()

    # 加载配置
    cfg = Config.from_yaml(args.config) if args.config else Config.from_dir()
    if cfg is None:
        cfg = Config({})

    est_csv = args.estimated_csv or cfg.bag_path
    ref_csv = args.reference_csv

    if not est_csv:
        print('错误: 请指定估计位姿CSV或配置bag_path')
        return

    # 参数合并
    tolerance = args.tolerance if args.tolerance is not None else cfg.sync_tolerance_ms
    min_samples = args.min_samples if args.min_samples is not None else cfg.min_samples
    output_dir = args.output_dir or cfg.output_dir

    # 1. 数据准备
    print('\n[1/3] 数据准备...')
    data = DataPrepPipeline.from_csv(
        est_csv,
        ref_csv,
        tolerance,
    ).run()

    # 2. 对齐 + 误差
    print('\n[2/3] 对齐与误差估计...')
    align_result, error = AlignmentPipeline(min_samples=min_samples).run(data.estimated, data.reference)
    print(f'\nAPE统计: mean={error.mean:.4f}m, rms={error.rms:.4f}m, max={error.max:.4f}m')

    # 3. 可视化 + 保存
    print('\n[3/3] 可视化...')
    plotter = Plotter(output_dir)
    fig_path = plotter.plot_comparison(
        error.aligned_positions,
        data.reference[['x', 'y', 'z']].to_numpy(),
        error.ape,
        title=f'APE mean={error.mean:.4f}m',
        show=args.show_plot,
    )
    print(f'  轨迹图: {fig_path}')

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    result_df = pd.DataFrame({
        'timestamp_ns': data.estimated['timestamp_ns'],
        'est_x': error.aligned_positions[:, 0],
        'est_y': error.aligned_positions[:, 1],
        'est_z': error.aligned_positions[:, 2],
        'ref_x': data.reference['x'],
        'ref_y': data.reference['y'],
        'ref_z': data.reference['z'],
        'ape': error.ape,
    })
    result_df.to_csv(out / 'evaluation_result.csv', index=False)
    np.save(out / 't_align.npy', align_result.t_align)
    print(f'  结果CSV: {out}/evaluation_result.csv')

    print('\n完成!')


if __name__ == '__main__':
    main()
