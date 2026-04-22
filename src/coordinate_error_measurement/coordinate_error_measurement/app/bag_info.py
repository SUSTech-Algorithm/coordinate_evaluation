#!/usr/bin/env python3
"""
Rosbag工具 - 查看话题列表

用法：
  python bag_info.py /path/to/rosbag
"""

import argparse

from ..core import RosbagLoader


def main():
    parser = argparse.ArgumentParser(description='查看rosbag话题列表')
    parser.add_argument('bag_path', help='rosbag路径')
    args = parser.parse_args()

    loader = RosbagLoader(args.bag_path)
    topics = loader.list_topics()

    print(f'\nrosbag: {args.bag_path}')
    print(f'话题总数: {len(topics)}\n')

    pose_topics = [(n, t) for n, t in topics if 'Pose' in t or 'Odom' in t]
    other_topics = [(n, t) for n, t in topics if n not in [p[0] for p in pose_topics]]

    if pose_topics:
        print('位姿相关话题:')
        for name, msg_type in pose_topics:
            print(f'  {name:45s} [{msg_type}]')

    if other_topics:
        print('\n其他话题:')
        for name, msg_type in other_topics[:20]:
            print(f'  {name:45s} [{msg_type}]')
        if len(other_topics) > 20:
            print(f'  ... 共 {len(other_topics)} 个')


if __name__ == '__main__':
    main()
