from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'coordinate_error_measurement'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # 安装配置文件
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=[
        'setuptools',
        'numpy',
        'scipy',
        'pyyaml',
    ],
    zip_safe=True,
    maintainer='fjienan',
    maintainer_email='fjienan@163.com',
    description='坐标误差测定工具包 - 用于记录和分析机器人位姿数据',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'bag_evaluator = coordinate_error_measurement.app.bag_evaluator:main',
            'csv_evaluator = coordinate_error_measurement.app.csv_evaluator:main',
            'bag_info = coordinate_error_measurement.app.bag_info:main',
            'bag_export = coordinate_error_measurement.app.bag_export:main',
        ],
    },
)
