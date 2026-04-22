#!/usr/bin/env python3
"""
Rosbag数据导出工具

将rosbag中的位姿话题导出为CSV

用法：
  python bag_export.py /path/to/rosbag

  # 指定话题
  python bag_export.py /path/to/rosbag -t /estimated_pose -o output.csv

  # 列出话题
  python bag_export.py /path/to/rosbag --list

  # 使用config中的默认话题
  python bag_export.py /path/to/rosbag --use-config
"""

import argparse
from datetime import datetime

from ..core import RosbagLoader, CSVLoader, Config


def main():
    parser = argparse.ArgumentParser(description='从rosbag导出位姿数据到CSV')
    parser.add_argument('bag_path', nargs='?', help='rosbag路径（覆盖配置）')
    parser.add_argument('-t', '--topic', help='话题名称（默认: estimated_topic from config）')
    parser.add_argument('-o', '--output', help='输出CSV路径')
    parser.add_argument('--list', action='store_true', help='列出话题')
    parser.add_argument('-c', '--config', help='配置文件路径')
    parser.add_argument('--use-config', action='store_true', help='使用config中的话题')

    args = parser.parse_args()

    # 加载配置
    cfg = Config.from_yaml(args.config) if args.config else Config.from_dir()
    if cfg is None:
        cfg = Config({})

    bag_path = args.bag_path or cfg.bag_path
    if not bag_path:
        print('错误: 请指定rosbag路径或配置bag_path')
        return

    loader = RosbagLoader(bag_path)

    if args.list:
        topics = loader.list_topics()
        print(f'\n话题列表:')
        for name, msg_type in topics:
            print(f'  {name:45s} [{msg_type}]')
        return

    topic = args.topic or (cfg.estimated_topic if args.use_config else None)
    if not topic:
        print('错误: 请指定话题 -t /your_topic 或使用 --use-config')
        return

    if not args.output:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_name = topic.replace('/', '_')
        args.output = f'pose_{safe_name}_{timestamp}.csv'

    print(f'\n读取话题: {topic}')
    df = loader.read_pose_topic(topic)
    print(f'  加载 {len(df)} 条数据')

    path = CSVLoader.save(df, args.output)
    print(f'\n已保存: {path}')


if __name__ == '__main__':
    main()