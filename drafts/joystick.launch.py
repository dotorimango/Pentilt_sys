"""조이스틱 수동 조작: joy_node + joystick_pantilt 를 한 번에 실행

  ros2 launch pantilt_system joystick.launch.py
  ros2 launch pantilt_system joystick.launch.py deadband:=0.15 speed:=0.5   # 값 바꿔 실행

joy_node         : 조이스틱(/dev/input/js0) -> /joy
joystick_pantilt : /joy -> ESP32(/dev/ttyUSB0) pan/tilt + WIRIS 줌
                   시작 시 ~/Documents/pantilt_offset_current.json 의 영점 오프셋을 ESP32에 다시 보낸다.

- 자동추적/키보드 노드와 같은 시리얼 포트를 쓰므로 한 번에 하나만 켠다.
- joystick_pantilt 는 respawn 하지 않는다 (포트를 다른 노드가 쓰고 있으면 바로 종료되는 게 맞다).
- 프로파일 yaml 은 쓰지 않는다 (조이스틱 파라미터는 프로파일에 없음).
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    args = [
        DeclareLaunchArgument("joy_device_id", default_value="0",
                              description="조이스틱 번호 (/dev/input/js<번호>)"),
        DeclareLaunchArgument("serial_port", default_value="/dev/ttyUSB0"),
        DeclareLaunchArgument("deadband", default_value="0.25",
                              description="스틱 데드밴드 (노드 기본 0.08은 너무 예민했음)"),
        DeclareLaunchArgument("speed", default_value="0.3",
                              description="pan/tilt 최대 속도 [rad/s]"),
        DeclareLaunchArgument("enable_button", default_value="-1",
                              description="이 버튼을 누를 때만 동작 (-1 = 항상 동작, 1 = 엄지버튼)"),
    ]

    joy = Node(
        package="joy",
        executable="joy_node",
        output="screen",
        parameters=[{
            "device_id": LaunchConfiguration("joy_device_id"),
            "deadzone": 0.05,
            "autorepeat_rate": 20.0,
        }],
        respawn=True,
        respawn_delay=2.0,
    )

    speed = LaunchConfiguration("speed")
    pantilt = Node(
        package="pantilt_system",
        executable="joystick_pantilt",
        output="screen",
        parameters=[{
            "serial_port": LaunchConfiguration("serial_port"),
            "axis_deadband": LaunchConfiguration("deadband"),
            "pan_speed_rad_s": speed,
            "tilt_speed_rad_s": speed,
            "enable_button": LaunchConfiguration("enable_button"),
        }],
    )

    return LaunchDescription(args + [joy, pantilt])
