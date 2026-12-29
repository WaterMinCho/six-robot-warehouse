import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32


class Stack(Node):
    def __init__(self):
        super().__init__('stack')
        self.done = self.create_publisher(Int32, 'step_done', 10)
        self.create_subscription(Int32, '/step_done', self.on_step, 10)

    def on_step(self, msg):
        if msg.data != 7:
            return
        self.done.publish(Int32(data=8))
        self.stack_box()

    def stack_box(self):
        self.get_logger().info('라벨 상자를 섹션에 쌓기 시작함')


def main():
    rclpy.init()
    rclpy.spin(Stack())
