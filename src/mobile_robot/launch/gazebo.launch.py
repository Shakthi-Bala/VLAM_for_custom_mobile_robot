from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from pathlib import Path


def generate_launch_description():
    pkg = Path(get_package_share_directory("mobile_robot"))
    default_model = str(pkg / "urdf" / "URDF_assembly.urdf")

    model_arg = DeclareLaunchArgument("model", default_value=default_model)

    # Load URDF as robot_description
    urdf_text = Path(default_model).read_text()

    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": urdf_text}],
        output="screen",
    )

    gazebo = ExecuteProcess(cmd=["gazebo", "--verbose"], output="screen")

    spawn = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-entity",
            "mobile_robot",
            "-topic",
            "robot_description",
            "-x",
            "0",
            "-y",
            "0",
            "-z",
            "0.1",
            "-Y",
            "0.0",
        ],
        output="screen",
    )

    return LaunchDescription([model_arg, rsp, gazebo, spawn])
