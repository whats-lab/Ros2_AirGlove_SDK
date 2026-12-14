from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

DRIVER_DEFAULTS = (
    ('listen_port', '4040'),
    ('spine_port', '4042'),
    ('publish_hz', '120.0'),
    ('haptics_timeout', '1.0'),
)


def generate_launch_description() -> LaunchDescription:
    args = [
        DeclareLaunchArgument(
            'hand_type', default_value='right', description="처리할 손: 'left' | 'right' | 'both'"
        ),
        DeclareLaunchArgument(
            'retarget',
            default_value='geort:orca_right',
            description=(
                '손 리타게팅: geort:<설정> (GeoRT) | dex:<손> (DexPilot, py_airglove_sdk[hand])'
            ),
        ),
        DeclareLaunchArgument(
            'robot_urdf',
            default_value='orca_hand_v2',
            description=(
                '0-fill 발행용 URDF: 손 폴더 이름 또는 URDF 경로 '
                '(dexhand_description 기준, {side} = left/right)'
            ),
        ),
        DeclareLaunchArgument(
            'input_namespace',
            default_value='',
            description=(
                '{ns}/{side}/joints 를 구독. 비우면 /airglove/pair{N} '
                '(다른 HandJoints 소스면 바꾼다)'
            ),
        ),
        DeclareLaunchArgument(
            'driver', default_value='true', description='airglove_driver 도 띄울지'
        ),
        DeclareLaunchArgument(
            'pair',
            default_value='1',
            description='Spine pair. 페어마다 이 launch 를 따로 띄운다 (driver 는 그 pair 만)',
        ),
        *[
            DeclareLaunchArgument(name, default_value=default, description='driver:=true 일 때')
            for name, default in DRIVER_DEFAULTS
        ],
    ]
    driver = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare('airglove_driver'), 'launch', 'driver.launch.py']
            )
        ),
        launch_arguments={
            name: LaunchConfiguration(name) for name in ['pair', *dict(DRIVER_DEFAULTS)]
        }.items(),
        condition=IfCondition(LaunchConfiguration('driver')),
    )
    return LaunchDescription(
        args
        + [
            driver,
            Node(
                package='airglove_retargeting',
                executable='airglove_retargeting',
                name=['airglove_retargeting_pair', LaunchConfiguration('pair')],
                output='screen',
                parameters=[
                    {
                        'pair': LaunchConfiguration('pair'),
                        'hand_type': LaunchConfiguration('hand_type'),
                        'retarget': LaunchConfiguration('retarget'),
                        'robot_urdf': LaunchConfiguration('robot_urdf'),
                        'input_namespace': LaunchConfiguration('input_namespace'),
                    }
                ],
            ),
        ]
    )
