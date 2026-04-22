#!/usr/bin/env python3
"""
Rosbag轨迹评估主程序
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from ..core import (
    DataPrepPipeline, list_bag_topics,
    AlignmentPipeline, Plotter, Config
)


def parse_args():
    p = argparse.ArgumentParser(description='Rosbag轨迹评估')
    p.add_argument('bag_path', nargs='?', help='rosbag路径（覆盖配置）')
    p.add_argument('-c', '--config', help='配置文件路径')
    p.add_argument('-e', '--estimated-topic')
    p.add_argument('-r', '--reference-topic')
    p.add_argument('--list', action='store_true')
    p.add_argument('--tolerance', type=float)
    p.add_argument('--min-samples', type=int, help='最小样本数（默认10）')
    p.add_argument('-o', '--output-dir')
    p.add_argument('--show-plot', action='store_true')
    return p.parse_args()


def resolve_config(args) -> Config:
    if args.config:
        return Config.from_yaml(args.config)
    cfg = Config.from_dir()
    if cfg is None:
        cfg = Config({})
    return cfg


def merge_args(cfg: Config, args) -> dict:
    return {
        'bag_path': args.bag_path or cfg.bag_path,
        'estimated_topic': args.estimated_topic or cfg.estimated_topic,
        'reference_topic': args.reference_topic or cfg.reference_topic,
        'sync_tolerance_ms': args.tolerance or cfg.sync_tolerance_ms,
        'min_samples': args.min_samples or cfg.min_samples,
        'output_dir': args.output_dir or cfg.output_dir,
    }


def main():
    args = parse_args()

    # 加载配置
    cfg = resolve_config(args)
    kw = merge_args(cfg, args)

    if args.list:
        topics = list_bag_topics(kw['bag_path'])
        print(f'\n话题列表:')
        for n, t in topics:
            print(f'  {n:45s} [{t}]')
        return

    # 1. 数据准备
    print('\n[1/3] 数据准备...')
    data = DataPrepPipeline.from_rosbag(
        kw['bag_path'],
        kw['estimated_topic'],
        kw['reference_topic'],
        kw['sync_tolerance_ms'],
    ).run()
    print(f'  匹配: {data.sync_stats["matched"]} 点')

    # 2. 对齐 + 误差
    print('\n[2/3] 对齐与误差估计...')
    align_result, error = AlignmentPipeline(
        min_samples=kw['min_samples'],
    ).run(data.estimated, data.reference)

    print('  T_align =')
    print(f'  {np.array2string(align_result.t_align, precision=6, suppress_small=True)}')
    print(f'\nAPE统计: mean={error.mean:.4f}m, rms={error.rms:.4f}m, max={error.max:.4f}m')

    # 3. 可视化 + 保存
    print('\n[3/3] 可视化...')
    plotter = Plotter(kw['output_dir'])
    fig_path = plotter.plot_comparison(
        error.aligned_positions,
        data.reference[['x', 'y', 'z']].to_numpy(),
        error.ape,
        title=f'APE mean={error.mean:.4f}m',
        show=args.show_plot,
    )
    print(f'  轨迹图: {fig_path}')

    # 保存结果
    out = Path(kw['output_dir'])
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