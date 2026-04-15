import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node

def generate_launch_description():
    # Tự động tìm package 'agv_description'
    pkg_share = FindPackageShare('agv_description').find('agv_description')
    pkg_path = os.path.join(FindPackageShare('agv_description').find('agv_description'), '..')

    # Cấu hình đường dẫn cho Gazebo tìm mesh
    gazebo_model_path = SetEnvironmentVariable(
        name='GAZEBO_MODEL_PATH',
        value=pkg_path
    )
    
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    world_path = os.path.join(pkg_share, 'world', 'new_map.world')

    with open(urdf_file, 'r') as f:
        robot_desc = f.read()

    # 1. Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_desc, 'use_sim_time': True}],
        output='screen'
    )

    # 2. Joint State Publisher
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 3. SLAM Toolbox
    slam_toolbox = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'mode': 'mapping',
            'map_frame': 'map',
            'odom_frame': 'odom',
            'base_frame': 'base_footprint',
            'scan_topic': '/scan',
            'use_map_saver': True,
            'max_laser_range': 3.5,
            'minimum_time_interval': 0.1,
            'transform_timeout': 0.5,
            'tf_buffer_duration': 30.0
        }]
    )

    # 4. Gazebo
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('gazebo_ros'), 'launch', 'gazebo.launch.py'])
        ]),
        launch_arguments={
            'verbose': 'true',
            'world': world_path
        }.items()
    )

    # 5. Spawn
    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'agv', '-x', '0', '-y', '0', '-z', '0.1'], 
        output='screen'
    )

    # 6. RViz2
    rviz2 = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', os.path.join(pkg_share, 'rviz', 'config.rviz')],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 7. Goal Follower
    goal_follower = Node(
        package='agv_description',
        executable='goal_follower.py',
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    return LaunchDescription([
        gazebo_model_path,
        gazebo,
        TimerAction(period=3.0, actions=[robot_state_publisher, joint_state_publisher]),
        TimerAction(period=5.0, actions=[spawn]),
        TimerAction(period=8.0, actions=[slam_toolbox]),
        TimerAction(period=10.0, actions=[rviz2, goal_follower])
    ])
