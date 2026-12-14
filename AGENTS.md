# Ros2_AirGlove_SDK

AirGlove 데이터 글러브용 ROS 2(Jazzy) 드라이버와 손 리타게팅. Spine이 보내는 손 관절·손목·장치 상태·알람을 토픽으로 내보내고 햅틱을 받으며, 손 관절을 로봇 손 관절각으로 바꾼다.

## 빌드·테스트·실행

Python 의존성(`requirements.txt`: airgloveclient_sdk, py_airglove_sdk. 손 모델은 py_airglove_sdk가 처음 쓸 때 받음) 설치 방법은 README의 "Installation"을 따른다 (ROS 시스템 Python에 설치).

```bash
colcon build --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
colcon test && colcon test-result --verbose
ros2 launch airglove_retargeting retargeting.launch.py    # 드라이버 + 리타게팅 (오른손, 기본 dex:orca)
```

리타게팅 테스트는 손 모델(`dexterous-hand-urdf`)이 같은 워크스페이스에 빌드되어 있어야 한다.

## 디렉터리 구조

- `airglove_msgs/`: 메시지 정의
- `airglove_driver/`: Spine → 토픽, 햅틱 → 글러브 (글러브를 여는 유일한 노드)
- `airglove_retargeting/`: 손 관절 → 로봇 손 `JointState`, `safety_gate`, `hand_view`
- `docker/`: 빌드·실행용 Docker 환경

## 하지 말 것

- main에 직접 push하지 않는다. 모든 변경은 PR로 올린다.
- ROS 2 패키지 이름(`airglove_*`)은 ROS 관례를 따르므로 레포 이름 규칙으로 바꾸지 않는다.
- 리타게팅 설정은 `dex:<손>`만 쓴다. GeoRT(`geort:*`)는 `py_airglove_sdk`에서 빠졌다.
