#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Odometry
import math

def euler_from_quaternion(x, y, z, w):
    t0 = +2.0 * (w * x + y * z)
    t1 = +1.0 - 2.0 * (x * x + y * y)
    roll_x = math.atan2(t0, t1)
    t2 = +2.0 * (w * y - z * x)
    t2 = +1.0 if t2 > +1.0 else t2
    t2 = -1.0 if t2 < -1.0 else t2
    pitch_y = math.asin(t2)
    t3 = +2.0 * (w * z + x * y)
    t4 = +1.0 - 2.0 * (y * y + z * z)
    yaw_z = math.atan2(t3, t4)
    return roll_x, pitch_y, yaw_z

class GoalFollower(Node):
    def __init__(self):
        super().__init__('goal_follower')
        self.subscription_goal = self.create_subscription(PoseStamped, '/goal_pose', self.goal_callback, 10)
        self.subscription_odom = self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.publisher_cmd_vel = self.create_publisher(Twist, '/cmd_vel', 10)
        
        self.current_pose = None
        self.goal_pose = None
        
        self.timer = self.create_timer(0.1, self.control_loop)
        
        self.get_logger().info('Goal Follower Node has been started.')

    def odom_callback(self, msg):
        self.current_pose = msg.pose.pose

    def goal_callback(self, msg):
        self.goal_pose = msg.pose
        self.get_logger().info(f'New Goal Received: x={self.goal_pose.position.x}, y={self.goal_pose.position.y}')

    def control_loop(self):
        if self.current_pose is None or self.goal_pose is None:
            return

        # Vị trí hiện tại
        curr_x = self.current_pose.position.x
        curr_y = self.current_pose.position.y
        orientation_q = self.current_pose.orientation
        _, _, curr_yaw = euler_from_quaternion(orientation_q.x, orientation_q.y, orientation_q.z, orientation_q.w)

        # Vị trí mục tiêu
        goal_x = self.goal_pose.position.x
        goal_y = self.goal_pose.position.y

        # Tính toán sai số
        dx = goal_x - curr_x
        dy = goal_y - curr_y
        distance = math.sqrt(dx**2 + dy**2)
        angle_to_goal = math.atan2(dy, dx)

        msg = Twist()

        # Nếu còn xa mục tiêu (> 0.1m)
        if distance > 0.1:
            # Điều khiển hướng (P controller)
            angle_error = angle_to_goal - curr_yaw
            # Normalize angle
            while angle_error > math.pi: angle_error -= 2 * math.pi
            while angle_error < -math.pi: angle_error += 2 * math.pi
            
            # Nếu lệch hướng quá nhiều (> 0.2 rad), xoay trước
            if abs(angle_error) > 0.3:
                msg.linear.x = 0.0
                msg.angular.z = 0.5 if angle_error > 0 else -0.5
            else:
                # Vừa đi vừa chỉnh hướng
                msg.linear.x = 0.3 # Tốc độ tịnh tiến
                msg.angular.z = 0.8 * angle_error # Tốc độ xoay tỉ lệ với sai số hướng
        else:
            # Đã đến mục tiêu, dừng lại và xóa mục tiêu
            self.get_logger().info('Goal Reached!')
            msg.linear.x = 0.0
            msg.angular.z = 0.0
            self.goal_pose = None

        self.publisher_cmd_vel.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = GoalFollower()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
