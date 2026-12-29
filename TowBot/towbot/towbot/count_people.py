import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image


class CountPeople(Node):
    """앞 카메라 영상이 들어오는 속도를 1초마다 출력함."""

    def __init__(self):
        super().__init__('count_people')
        self.frames = 0
        self.create_subscription(Image, 'front_camera/image', self.on_image, 10)
        self.create_timer(1.0, self.report)

    def on_image(self, _):
        self.frames += 1

    def report(self):
        self.get_logger().info(f'{self.frames} fps')
        self.frames = 0


def main():
    rclpy.init()
    rclpy.spin(CountPeople())
