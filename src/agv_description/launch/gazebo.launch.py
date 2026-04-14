import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node

def generate_launch_description():
    # Tự động tìm package 'agv_description' thay vì đường dẫn tuyệt đối
    pkg_share = FindPackageShare('agv_description').find('agv_description')
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    world_path = os.path.join(pkg_share, 'world', 'map.world')

    with open(urdf_file, 'r') as f:
        robot_desc = f.read()

    # 1. Chạy robot_state_publisher để publish /robot_description ra toàn hệ thống
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_desc, 'use_sim_time': True}],
        output='screen'
    )

    # 2. Khởi động Gazebo
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('gazebo_ros'), 'launch', 'gazebo.launch.py'])
        ]),
        launch_arguments={
            'verbose': 'true',
            'world': world_path
        }.items()
    )

    # 3. Spawn robot lấy dữ liệu TỪ TOPIC thay vì từ file. 
    # Mức z = 0.1 để robot thả nhẹ xuống đất, tránh bị nảy mạnh lên trời.
    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'agv', '-x', '0', '-y', '0', '-z', '0.1'], 
        output='screen'
    )

    return LaunchDescription([robot_state_publisher, gazebo, spawn])