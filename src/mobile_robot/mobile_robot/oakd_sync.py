#!/usr/bin/env python3
import rclpy
from rclpy.node import Node

import message_filters
import numpy as np
from scipy.spatial.transform import Rotation as R

from sensor_msgs.msg import Image, CameraInfo, Imu
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion, Vector3


class OakSyncIMUOdom(Node):

    def __init__(self):
        super().__init__('oak_sync_imu_odom')

        self.get_logger().info("Starting OAK-D Sync + IMU Odometry Node")

        # --- IMU STATE ---
        self.prev_time = None
        self.position = np.zeros(3)     # x, y, z
        self.velocity = np.zeros(3)     # vx, vy, vz
        self.orientation = R.identity() # quaternion

        # Gravity vector
        self.g = np.array([0.0, 0.0, 9.81])

        # gyro + accel biases (optional)
        self.gyro_bias = np.zeros(3)
        self.acc_bias = np.zeros(3)

        # Subscribers
        rgb_sub = message_filters.Subscriber(self, Image, '/oak/rgb/image_raw')
        depth_sub = message_filters.Subscriber(self, Image, '/oak/stereo/image_raw')
        caminfo_sub = message_filters.Subscriber(self, CameraInfo, '/oak/stereo/camera_info')
        imu_sub = message_filters.Subscriber(self, Imu, '/oak/imu/data')

        # Sync
        self.ts = message_filters.ApproximateTimeSynchronizer(
            [rgb_sub, depth_sub, caminfo_sub, imu_sub],
            queue_size=50,
            slop=0.03
        )
        self.ts.registerCallback(self.synced_callback)

        # Publishers
        self.rgb_pub = self.create_publisher(Image, '/synced/rgb', 10)
        self.depth_pub = self.create_publisher(Image, '/synced/depth', 10)
        self.caminfo_pub = self.create_publisher(CameraInfo, '/synced/camera_info', 10)
        self.imu_pub = self.create_publisher(Imu, '/synced/imu', 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 50)

        self.last_log_time = self.get_clock().now()


    def synced_callback(self, rgb, depth, caminfo, imu_msg):

        # --- Publish synced sensor streams ---
        self.rgb_pub.publish(rgb)
        self.depth_pub.publish(depth)
        self.caminfo_pub.publish(caminfo)
        self.imu_pub.publish(imu_msg)

        # --- Extract IMU data ---
        ax = imu_msg.linear_acceleration.x
        ay = imu_msg.linear_acceleration.y
        az = imu_msg.linear_acceleration.z
        gx = imu_msg.angular_velocity.x
        gy = imu_msg.angular_velocity.y
        gz = imu_msg.angular_velocity.z

        accel = np.array([ax, ay, az]) - self.acc_bias
        gyro = np.array([gx, gy, gz]) - self.gyro_bias

        # --- Time delta ---
        t = imu_msg.header.stamp.sec + imu_msg.header.stamp.nanosec * 1e-9
        if self.prev_time is None:
            self.prev_time = t
            return
        dt = t - self.prev_time
        self.prev_time = t

        if dt <= 0 or dt > 0.1:
            return

        # --- Orientation update (gyroscope integration) ---
        delta_rot = R.from_rotvec(gyro * dt)
        self.orientation = self.orientation * delta_rot

        # --- Rotate accel to world frame ---
        accel_world = self.orientation.apply(accel)

        # --- Remove gravity ---
        accel_world -= self.g

        # --- Integrate velocity and position ---
        self.velocity += accel_world * dt
        self.position += self.velocity * dt

        # --- Publish odometry ---
        odom = Odometry()
        now = rgb.header.stamp

        odom.header.stamp = now
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'

        # Position
        odom.pose.pose.position.x = float(self.position[0])
        odom.pose.pose.position.y = float(self.position[1])
        odom.pose.pose.position.z = float(self.position[2])

        # Orientation
        q = self.orientation.as_quat()  # xyzw
        odom.pose.pose.orientation = Quaternion(x=q[0], y=q[1], z=q[2], w=q[3])

        # Velocity (optional)
        odom.twist.twist.linear = Vector3(
            x=float(self.velocity[0]),
            y=float(self.velocity[1]),
            z=float(self.velocity[2])
        )

        self.odom_pub.publish(odom)

        # LOG periodically
        now_clock = self.get_clock().now()
        if (now_clock - self.last_log_time).nanoseconds > 2_000_000_000:
            self.get_logger().info(f"IMU-Odom pose: x={self.position[0]:.2f}, y={self.position[1]:.2f}")
            self.last_log_time = now_clock



def main(args=None):
    rclpy.init(args=args)
    node = OakSyncIMUOdom()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
