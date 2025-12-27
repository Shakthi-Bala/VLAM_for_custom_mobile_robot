from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'mobile_robot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        # Required for ROS 2 to find the package
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

        # Install launch files
        (os.path.join('share', package_name, 'launch'),
         glob(os.path.join('launch', '*.py'))),

        # Install URDF files
        (os.path.join('share', package_name, 'urdf'),
         glob(os.path.join('urdf', '*'))),

        # Install config files
        (os.path.join('share', package_name, 'config'),
         glob(os.path.join('config', '*'))),

        # 🔹 Install meshes (this is what fixes your RViz error)
        (os.path.join('share', package_name, 'meshes'),
         glob(os.path.join('meshes', '*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='alien',
    maintainer_email='shakthibala2004@gmail.com',
    description='Mobile robot package with differential drive and RViz display.',
    license='Apache License 2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # ros2 run mobile_robot cmd_vel_bridge
            'cmd_vel_bridge = mobile_robot.cmd_vel_bridge:main',
        ],
    },
)
