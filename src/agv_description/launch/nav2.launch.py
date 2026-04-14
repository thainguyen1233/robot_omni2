import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    pkg_share = FindPackageShare('agv_description').find('agv_description')
    nav2_bringup_share = FindPackageShare('nav2_bringup').find('nav2_bringup')
    
    # ĐƯỜNG DẪN ĐẾN FILE MAP BẠN VỪA LƯU
    map_yaml_file = '/home/phamquanghoan/my_map.yaml'
    
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    with open(urdf_file, 'r') as f:
        robot_description = f.read()

    return LaunchDescription([
        # 1. Robot State Publisher
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        ),

        # 2. Map Server (Đọc bản đồ đã lưu)
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='map_server',
            parameters=[{'yaml_filename': map_yaml_file}, {'use_sim_time': True}]
        ),

        # 3. AMCL (Bộ định vị robot trên bản đồ)
        # 3. AMCL (Định vị)
        Node(
            package='nav2_amcl',
            executable='amcl',
            name='amcl',
            parameters=[{
              'use_sim_time': True,
            'base_frame_id': 'base_link',    # Khớp với robot của bạn
             'odom_frame_id': 'odom',
            'map_frame_id': 'map',
             'scan_topic': '/scan',
            'set_initial_pose': True,        # Tự động nhận vị trí ban đầu nếu được
    }]
),

        # 4. Lifecycle Manager (Kích hoạt các node trên theo đúng trình tự)
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            parameters=[{'use_sim_time': True},
                        {'autostart': True},
                        {'node_names': ['map_server', 'amcl', 'planner_server', 'controller_server', 'bt_navigator', 'waypoint_follower']}]
        ),

        # 5. Nav2 (Bộ não điều hướng)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(nav2_bringup_share, 'launch', 'navigation_launch.py')),
            launch_arguments={'use_sim_time': 'true'}.items()
        ),

        # 6. RViz2
        Node(
            package='rviz2',
            executable='rviz2',
            parameters=[{'use_sim_time': True}],
        ),
    ])