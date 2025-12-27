from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from pathlib import Path


def generate_launch_description():

    pkg = Path(get_package_share_directory("mobile_robot"))

    default_model = str(pkg / "urdf" / "URDF_assembly.urdf")
    default_rviz = str(pkg / "config" / "correct_display.rviz")

    model_arg = DeclareLaunchArgument("model", default_value=default_model)
    rviz_arg = DeclareLaunchArgument("rvizconfig", default_value=default_rviz)

    urdf_text = Path(default_model).read_text()
    robot_description = {"robot_description": urdf_text}

    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[robot_description],
        output="screen",
    )

    jsp_gui = Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        output="screen",
    )

    control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=[
            robot_description,
            str(pkg / "config" / "diff_drive.yaml"),
        ],
        output="screen",
    )

    spawner_jsb = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster"],
        output="screen",
    )

    spawner_diffdrive = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["diff_drive_controller"],
        output="screen",
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        arguments=["-d", LaunchConfiguration("rvizconfig")],
        output="screen",
    )

    # ---- Bridge Node ----
    bridge = Node(
        package="mobile_robot",
        executable="cmd_vel_bridge",
        name="cmd_vel_bridge",
        output="screen",
    )

    return LaunchDescription([
        model_arg,
        rviz_arg,

        rsp,
        jsp_gui,
        control_node,
        spawner_jsb,
        spawner_diffdrive,
        bridge,
        rviz,
    ])
