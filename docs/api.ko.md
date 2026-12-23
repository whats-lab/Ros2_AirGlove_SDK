# API 레퍼런스

<p><a href="api.md">English</a> | <b>한국어</b></p>

Spine 3.0.0, airgloveclient_sdk 1.0.0, py_airglove_sdk 1.0.0 기준입니다.

- [토픽](#토픽)
- [메시지](#메시지)
- [노드](#노드)
- [launch 파일](#launch-파일)
- [Python 헬퍼](#python-헬퍼)

## 토픽

`{N}` 은 Spine 페어(`pair` 파라미터, 기본 1), `{side}` 는 `left` 또는 `right` 입니다.

| 토픽 | 타입 | 발행 → 구독 | QoS |
|---|---|---|---|
| `/airglove/pair{N}/{side}/joints` | `airglove_msgs/HandJoints` | 드라이버 → | best effort, depth 1 |
| `/airglove/pair{N}/{side}/wrist` | `airglove_msgs/WristOrientation` | 드라이버 → | best effort, depth 1 |
| `/airglove/pair{N}/status` | `airglove_msgs/DeviceStatus` | 드라이버 →, 1 Hz | reliable, depth 10 |
| `/airglove/pair{N}/alarm` | `airglove_msgs/Alarm` | 드라이버 → | reliable, depth 10 |
| `/airglove/pair{N}/{side}/haptics` | `airglove_msgs/Haptics` | → 드라이버 | reliable, depth 10 |
| `/airglove/pair{N}/{side}/haptics_result` | `airglove_msgs/HapticsResult` | 드라이버 → | reliable, depth 10 |
| `/airglove/pair{N}/joint_states` | `sensor_msgs/JointState` | 리타게팅 → (`hand_type` 이 `left` 또는 `right`) | reliable, depth 10 |
| `/airglove/pair{N}/{side}_hand/joint_states` | `sensor_msgs/JointState` | 리타게팅 → (`hand_type:=both`) | reliable, depth 10 |

`joints`, `wrist` 는 best effort QoS 로 구독하세요. reliable 로 구독하면 아무것도 받지 못합니다.

## 메시지

패키지 `airglove_msgs`. `Haptics` 를 뺀 모든 메시지에 `pair` 가 있습니다. `header.stamp` 는 드라이버가 값을
받은 시각입니다(Spine 은 시각을 보내지 않음). 손 상수: `SIDE_LEFT=0`, `SIDE_RIGHT=1`, `Alarm` 에는
`SIDE_UNKNOWN=255` 도 있습니다.

### HandJoints

Spine OSC 메시지 1(왼손), 2(오른손).

| 필드 | 타입 | 의미 |
|---|---|---|
| `header` | `std_msgs/Header` | `frame_id` = `airglove_{side}_wrist` |
| `side` | `uint8` | |
| `pair` | `uint32` | |
| `seq` | `uint32` | 드라이버가 그 손에서 받은 프레임 수 |
| `joints` | `float32[208]` | 26관절 × `[qx qy qz qw px py pz radius]` (`JOINT_COUNT=26`, `JOINT_FIELDS=8`) |
| `valid` | `bool[26]` | Spine 이 유한하지 않은 값을 보냈으면 false. 그 관절은 원점, 단위 회전으로 채움 |

- **관절 순서:** OpenXR 순서(`PALM`, `WRIST`, `THUMB_METACARPAL` … `LITTLE_TIP`)입니다.
- **좌표:** 손목 기준(`WRIST` = 단위)이고, 단위는 미터입니다.
- **축:** 양손 모두 OpenXR 손 관절 축입니다. −Z 가 손끝 방향 뼈, +Y 가 손등입니다.

### WristOrientation

Spine OSC 메시지 18(왼손), 19(오른손).

| 필드 | 타입 | 의미 |
|---|---|---|
| `header`, `side`, `pair`, `seq` | | `HandJoints` 와 같음 |
| `raw` | `float32[4]` | Spine 이 보낸 그대로의 손등 IMU 쿼터니언 |

`raw` 는 센서의 `[w, x, y, z]` 를 `[y, x, z, −w]` 로 재배열한 값이고 정규화하지 않았습니다. 어떤 월드·ROS
좌표계도 아니고 손목 자세도 아닙니다. 자체 센서-월드 정렬과 함께만 쓰세요.

### DeviceStatus

Spine OSC 메시지 3, 14.

| 필드 | 타입 | 의미 |
|---|---|---|
| `header`, `pair` | | |
| `left_connected`, `right_connected` | `bool` | 글러브가 Spine 에 연결됨 |
| `spine_protocol` | `int32` | Spine 3.0.0 이면 3. Spine 이 하트비트에 응답하기 전에는 0 |
| `spine_age` | `float32` | 마지막 하트비트 응답 후 초. 아직 없으면 −1 |

Spine 이 켜져 있는데 `spine_protocol` 이 0, `spine_age` 가 −1 이면 `listen_port` 가 Spine 이 이 페어를 보내는 포트와 다른 것입니다.

### Alarm

Spine OSC 메시지 13.

| 필드 | 타입 | 의미 |
|---|---|---|
| `header`, `pair` | | |
| `code` | `string` | 예: `RESTART`, `ATLAS_DEVICE_ERROR` |
| `side` | `uint8` | Spine 이 손을 지정하지 않으면 `SIDE_UNKNOWN` |

### Haptics

Spine OSC 메시지 9(왼손), 10(오른손). 손은 토픽으로 정해집니다.

| 필드 | 타입 | 의미 |
|---|---|---|
| `strength` | `uint8[5]` | 엄지, 검지, 중지, 약지, 소지. `OFF=0`, `WEAK=1`, `MEDIUM=2`, `STRONG=3`. 3 보다 크면 3 으로 자름 |

### HapticsResult

Spine OSC 메시지 11(왼손), 12(오른손).

| 필드 | 타입 | 의미 |
|---|---|---|
| `header`, `pair`, `side` | | |
| `success` | `bool` | 글러브가 연결돼 있지 않거나 이전 명령을 처리 중이면 false |

## 노드

### airglove_driver

실행 파일 `airglove_driver`(패키지 `airglove_driver`). 프로세스 하나가 페어 하나 이상을 맡고, 페어마다
`airglove_driver_pair{N}` 노드를 띄웁니다. 각 노드는 위 표의 자기 페어 토픽을 발행·구독합니다.

| 파라미터 | 기본값 | 의미 |
|---|---|---|
| `pair` | `1` | 페어 하나(`2`) 또는 목록(`[1,3]`) |
| `listen_port` | `4040` | Spine 이 이 페어들을 보내는 UDP 포트(Spine `--osc-pair-ports`, 설정하지 않으면 4040) |
| `spine_port` | `4042` | Spine 이 받는 UDP 포트 |
| `publish_hz` | `120.0` | 새 프레임 확인 주기 |
| `haptics_timeout` | `1.0` | 햅틱 명령이 이 시간(초) 동안 없으면 0 을 보냄. `0` 이면 끔. `haptics_keyboard` 를 쓰면 0.3 초보다 길게 |

파라미터는 프로세스 안의 모든 페어에 똑같이 적용되므로, 한 프로세스의 페어는 모두 같은 `listen_port` 로 와야 합니다.
Spine 이 서로 다른 포트로 보내는 페어는 드라이버를 따로 띄웁니다.

**시작 오류**
- `pair` 가 잘못되면(1 미만, 빈 목록, 중복) 프로세스 전체가 멈춥니다.
- 어떤 페어의 client 가 시작하지 못하면 그 페어만 로그를 남기고 건너뜁니다.
- 시작한 페어가 하나도 없으면 프로세스가 끝납니다.
- 다른 프로세스가 이미 `listen_port` 로 받고 있으면 client 가 `bind ... failed` 로 실패합니다.

**햅틱 끄기.** Spine 에는 "N초 동안 진동" 명령이 없어서 드라이버가 0 을 보내 끕니다.
- **0 을 보내는 경우:**
  - 명령 없이 `haptics_timeout` 이 지났을 때
  - 그 햅틱 토픽의 발행자가 두 번 연속 확인에서 없을 때(1초마다 확인)
  - 드라이버가 종료할 때
- **재전송:** 끄기는 0.2 초 간격으로 최소 두 번 보내고, Spine 이 `success` 를 알릴 때까지 최대 5초 동안 다시 보냅니다.
- **반복된 0:** 발행자가 0 을 반복해 보내도 다시 전달하지 않습니다.

### haptics_keyboard

실행 파일 `haptics_keyboard`(패키지 `airglove_driver`), 노드 `airglove_haptics_keyboard`. 키보드로 한 손
다섯 손가락의 세기를 정합니다. 키 `0`–`3` 이 세기이고, `q` 또는 Ctrl-D 로 끝납니다. 세기가 0 보다 크면
0.3 초마다 다시 보내고, 끝날 때 0 을 보냅니다.

| 파라미터 | 기본값 | 의미 |
|---|---|---|
| `side` | `left` | `left` 또는 `right` |
| `pair` | `1` | |

### airglove_retargeting

실행 파일 `airglove_retargeting`(패키지 `airglove_retargeting`), 노드 이름은 `airglove_retargeting` 입니다.
`retargeting.launch.py` 로 띄우면 `airglove_retargeting_pair{N}` 이 됩니다.

| 파라미터 | 기본값 | 의미 |
|---|---|---|
| `hand_type` | `right` | `left`, `right`, `both` |
| `retarget` | `dex:orca` | `dex:<손>`(예: `dex:orca`, `dex:dg5f_s`, `dex:robotis`, `dex:allegro`) 또는 손 설정 yaml 경로 |
| `robot_urdf` | `orca_hand_v2` | 손 모델(RoboticsHandURDF_Assets)의 손 폴더 이름 또는 URDF 경로(절대 경로 또는 손 모델 폴더 기준, `{side}` 치환) |
| `pair` | `1` | 출력 토픽을 정함. `input_namespace` 가 비어 있으면 입력 토픽도 정함 |
| `input_namespace` | `''` | `{input_namespace}/{side}/joints` 를 구독. 비우면 `/airglove/pair{N}` |

- **입출력:** `{input_namespace}/{side}/joints` 의 `HandJoints` 를 구독하고, 위 표의 토픽으로 `JointState`(이름, 위치)를 발행합니다.
- **출력 관절:** `robot_urdf` 손의 고정되지 않은 관절을 모두 담습니다. 엔진이 움직이지 않는 관절은 0 입니다.
  맞는 URDF 를 찾지 못하면 엔진이 움직이는 관절만 발행합니다.
- **건너뛰는 프레임:** 유효한 관절이 하나도 없는 프레임은 건너뜁니다. 엔진이 실패한 프레임도 건너뛰고, 그 실패 로그는 1초에 한 번만 남깁니다.

### safety_gate

실행 파일 `safety_gate`(패키지 `airglove_retargeting`), 노드 `safety_gate`. 관절 명령을 `output_hz` 로
걸러서 내보냅니다.

| 파라미터 | 기본값 | 의미 |
|---|---|---|
| `robot_description` | 필수 | URDF XML. 관절 한계를 여기서 읽음 |
| `limits_override` | `''` | YAML `{관절: {lower, upper, velocity}}`. URDF 한계를 좁히기만 함 |
| `timeout` | `0.2` | 명령이 이 시간(초) 동안 없으면 마지막 위치를 유지 |
| `output_hz` | `100.0` | 출력 주기 |
| `enable_deadman` | `false` | `~/enable` 이 true 인 동안에만 움직임 |

| 인터페이스 | 타입 | 의미 |
|---|---|---|
| `~/command_raw` (sub) | `sensor_msgs/JointState` | 목표 위치 |
| `~/command_safe` (pub) | `sensor_msgs/JointState` | 한계 안으로 자르고 속도를 제한한 위치 |
| `~/enable` (sub, deadman 일 때만) | `std_msgs/Bool` | deadman 스위치 |
| `~/estop` (srv) | `std_srvs/Trigger` | 비상정지 래칭. reset 전까지 마지막 위치 유지 |
| `~/reset` (srv) | `std_srvs/Trigger` | 비상정지 해제. 속도 제한을 지키며 다시 움직임 |

첫 명령을 받기 전에는 아무것도 발행하지 않습니다. URDF 한계가 없는 관절은 마지막 값(처음엔 0)을 유지합니다.

## launch 파일

### airglove_driver/driver.launch.py

`airglove_driver` 를 띄웁니다. 인자는 노드 파라미터와 같습니다: `pair`(`1`), `listen_port`(`4040`),
`spine_port`(`4042`), `publish_hz`(`120.0`), `haptics_timeout`(`1.0`).

### airglove_retargeting/retargeting.launch.py

`airglove_retargeting` 을 `airglove_retargeting_pair{N}` 으로 띄우고, 원하면 같은 페어의 드라이버도 띄웁니다.

| 인자 | 기본값 | 의미 |
|---|---|---|
| `hand_type`, `retarget`, `robot_urdf`, `input_namespace` | 노드와 같음 | |
| `pair` | `1` | 페어 하나. 페어마다 launch 를 따로 띄움 |
| `driver` | `true` | 이 페어의 `driver.launch.py` 도 띄움 |
| `listen_port`, `spine_port`, `publish_hz`, `haptics_timeout` | 드라이버와 같음 | `driver:=true` 일 때 사용 |

### airglove_retargeting/hand_view.launch.py

리타게팅 출력을 로봇 손 모델로 보여 줍니다. `robot_state_publisher`, `joint_state_publisher_gui`, rviz 를 띄웁니다.

| 인자 | 기본값 | 의미 |
|---|---|---|
| `model` | `orca_hand_v2` | 손 모델의 손 폴더 이름 |
| `side` | `right` | 로봇 손 쪽. 글러브 쪽과 같음 |
| `pair` | `1` | `/airglove/pair{N}/joint_states` 를 표시 |
| `urdf` | `''` | `model` 대신 쓸 URDF 경로(절대 경로 또는 손 모델 폴더 기준, `{side}` 치환) |
| `gui` | `true` | 관절 슬라이더. 라이브 리타게팅을 보려면 `false` |
| `rviz` | `true` | rviz 실행 |

- **URDF 찾기:** `model` 폴더 안에서 `<model>_<side>.urdf`, `<model>.urdf`, `urdf/<side>.urdf` 순으로 찾고,
  없으면 유일한 `*<side>.urdf` 를 씁니다.
- **손 모델과 메시:** py_airglove_sdk 가 처음 쓸 때 `~/.cache/py_airglove_sdk/` 에 받습니다. 메시를 받지 못하면 rviz 에 메시가 보이지 않습니다.
- **`hand_type:=both` 일 때:** 한 손만 보려면 그 손의 토픽을 relay 하세요. 예를 들어 `topic_tools` 로
  `ros2 run topic_tools relay /airglove/pair1/left_hand/joint_states /airglove/pair1/joint_states` 를 실행합니다.

## Python 헬퍼

`airglove_driver.topics` 는 토픽 이름을 만들어 줍니다. 다른 노드에서 이름을 직접 적지 않아도 됩니다.

| 이름 | 값 |
|---|---|
| `SIDES` | `('left', 'right')` |
| `DEFAULT_PAIR` | `1` |
| `namespace(pair=1)` | `/airglove/pair{N}` |
| `joints_topic(side, pair=1)` | `/airglove/pair{N}/{side}/joints` |
| `wrist_topic(side, pair=1)` | `/airglove/pair{N}/{side}/wrist` |
| `haptics_topic(side, pair=1)` | `/airglove/pair{N}/{side}/haptics` |
| `haptics_result_topic(side, pair=1)` | `/airglove/pair{N}/{side}/haptics_result` |
| `status_topic(pair=1)` | `/airglove/pair{N}/status` |
| `alarm_topic(pair=1)` | `/airglove/pair{N}/alarm` |
| `wrist_frame(side)` | `airglove_{side}_wrist` |
