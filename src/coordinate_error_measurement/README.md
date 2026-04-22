# coordinate_error_measurement

轨迹误差评估工具

## 安装

```bash
pip install pyyaml scipy numpy matplotlib
cd ~/ros2_ws
colcon build --packages-select coordinate_error_measurement
source install/setup.bash
```

## 配置 (config/evaluation.yaml)

```yaml
# 数据源
bag_path: '/path/to/rosbag'
estimated_topic: '/estimated_pose'
reference_topic: '/reference_pose'

# 同步参数
sync_tolerance_ms: 50.0
min_samples: -1  # -1: 全轨迹对齐; >0: 仅用前N帧估计

# 输出
output_dir: './output'
```

## 工具

### 评估rosbag轨迹

```bash
# 加载默认配置
ros2 run coordinate_error_measurement bag_evaluator

# 指定rosbag（覆盖配置）
ros2 run coordinate_error_measurement bag_evaluator /path/to/rosbag

# 指定配置文件
ros2 run coordinate_error_measurement bag_evaluator -c /path/to/config.yaml

# 列出话题
ros2 run coordinate_error_measurement bag_info /path/to/rosbag
```

### 评估CSV轨迹

```bash
# 使用config中的话题
ros2 run coordinate_error_measurement csv_evaluator --use-config

# 指定CSV文件
ros2 run coordinate_error_measurement csv_evaluator estimated.csv reference.csv

### 导出rosbag到CSV

```bash
# 使用config中的话题
ros2 run coordinate_error_measurement bag_export /path/to/rosbag --use-config

# 指定话题
ros2 run coordinate_error_measurement bag_export /path/to/rosbag -t /pose -o output.csv
```

## 输出

### 数据文件
- `evaluation_result.csv` - 误差数据
- `t_align.npy` - 对齐变换矩阵

### 可视化图表

可视化使用 matplotlib 库生成，默认保存到 `output_dir`。

#### 轨迹对比图（4子图）
`trajectory_comparison.png`
- **XY平面**：轨迹俯视图，蓝线=估计，红线=参考
- **APE曲线**：每帧误差随帧号变化
- **APE直方图**：误差分布统计
- **3D轨迹**：轨迹立体视图

#### 其他图表
- `trajectory_3d.png` - 纯3D轨迹图
- `ape_over_time.png` - 误差随时间变化

#### 实时显示
添加 `--show-plot` 参数可弹窗显示图表（交互模式下）。