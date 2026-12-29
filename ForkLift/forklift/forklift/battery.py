import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState


class Battery(Node):
    """1초마다 배터리 잔량을 0.1%씩 줄여서 발행함."""

    def __init__(self):
        super().__init__('battery')
        self.left = 1.0
        self.publisher = self.create_publisher(BatteryState, 'battery', 10)
        self.create_timer(1.0, self.publish)

    def publish(self):
        self.left = max(0.0, self.left - 0.001)
        self.publisher.publish(BatteryState(percentage=self.left))


def main():
    rclpy.init()
    rclpy.spin(Battery())
