<p align="center"><img src="banner.jpg" alt="WHATs LAB" width="100%"></p>

<h1 align="center">Ros2_AirGlove_SDK</h1>

<p align="center"><b>English</b> | <a href="README.ko.md">한국어</a></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--ND%204.0%20based-lightgrey.svg" alt="License"/></a>
  <a href="https://docs.ros.org/en/jazzy/"><img src="https://img.shields.io/badge/ROS_2-Jazzy-blue.svg" alt="ROS 2"/></a>
  <img src="https://img.shields.io/badge/Spine-3.0.0-green.svg" alt="Spine"/>
</p>

ROS 2 driver and hand retargeting for the **AirGlove** data glove by WHATs LAB Corp.
The driver publishes what Spine (WHATs LAB's glove middleware) sends (26 OpenXR hand joints
per hand, the wrist rotation, device status and alarms) and takes finger haptics. The retargeting
package turns the hand joints into robot-hand joint angles.

<p align="center"><img src="readme/real2sim_hand.jpg" alt="real-to-sim hand" width="80%"></p>

## Packages

| Package | What it does | Depends on |
|---|---|---|
| `airglove_msgs` | Messages, one per Spine message: `HandJoints`, `WristOrientation`, `DeviceStatus`, `Alarm`, `Haptics`, `HapticsResult` | — |
| `airglove_driver` | Spine 3.0.0 → topics, haptics → glove. The only node that opens the glove. | [AirGloveClient_SDK](https://github.com/whats-lab/AirGloveClient_SDK) (pip) |
| `airglove_retargeting` | `HandJoints` → robot-hand `JointState` (DexPilot), joint-command `safety_gate`, `hand_view` | [py_airglove_sdk](https://github.com/whats-lab/Py_AirGlove_SDK) (pip) |

Spine sends to localhost, so run `airglove_driver` on the Spine PC. By default every pair goes to
UDP 4040, and only one process can receive on that port. The retargeting node only subscribes to topics and can run anywhere on the ROS network.
It accepts any source that publishes `airglove_msgs/HandJoints` (e.g. a headset hand-tracking bridge).

## Topics

Every topic sits under its Spine pair, `/airglove/pair{N}` (`N` = `pair`, 1 when omitted), e.g. `/airglove/pair1/right/joints`.

| Topic | Type | Direction | Notes |
|---|---|---|---|
| `/airglove/pair{N}/{left,right}/joints` | `airglove_msgs/HandJoints` | driver → | each new hand frame, checked `publish_hz` times a second (120). 26 × `[qx qy qz qw px py pz radius]`, wrist-relative, metres, OpenXR joint order and axes; `valid[26]` |
| `/airglove/pair{N}/{left,right}/wrist` | `airglove_msgs/WristOrientation` | driver → | back-of-hand rotation aligned to the coordinate frame, as Spine sends it (xyzw), not a wrist pose |
| `/airglove/pair{N}/status` | `airglove_msgs/DeviceStatus` | driver → | 1 Hz: gloves connected, Spine protocol (3), heartbeat age |
| `/airglove/pair{N}/alarm` | `airglove_msgs/Alarm` | driver → | `RESTART`, `ATLAS_DEVICE_ERROR` |
| `/airglove/pair{N}/{left,right}/haptics` | `airglove_msgs/Haptics` | → driver | 5 strengths (thumb..little), 0 off · 1 weak · 2 medium · 3 strong |
| `/airglove/pair{N}/{left,right}/haptics_result` | `airglove_msgs/HapticsResult` | driver → | result of the last haptics command |
| `/airglove/pair{N}/joint_states` | `sensor_msgs/JointState` | retargeting → | robot-hand joints; `/airglove/pair{N}/{side}_hand/joint_states` when `hand_type:=both` |

Publish `Haptics` continuously while the glove should vibrate. The driver sends zeros:

- when no command has arrived for `haptics_timeout` (1 s; `0` keeps the last command until zeros are sent)
- when no node publishes on that haptics topic any more, e.g. the sender crashed (checked once a second; zeros go
  out after two checks in a row, about 2 s)
- when it exits

A stop goes out at least twice, 0.2 s apart, and is resent until Spine confirms it (`success` true), for up to 5 s.
Repeated zeros from a publisher are not forwarded again. Spine itself turns haptics off when it has not heard the
driver for 3 s.

See the [API reference](docs/api.md) for all topics, messages, nodes and launch arguments.

## Messages

All messages carry the Spine pair (`pair`, `/pair/N`) and, where it applies, `side` (`SIDE_LEFT=0`, `SIDE_RIGHT=1`).
`header.stamp` is the time the driver received the value (Spine sends no timestamps).

| Message | Spine OSC message | Fields |
|---|---|---|
| `HandJoints` | 1 / 2 | `joints[208]`: 26 OpenXR joints (PALM, WRIST, THUMB_METACARPAL .. LITTLE_TIP) × `[qx qy qz qw px py pz radius]`, metres, relative to the wrist (WRIST = identity); OpenXR hand-joint axes for both hands (−Z along the bone towards the fingertip, +Y on the back of the hand). `valid[j]` is false when Spine sent a non-finite value for joint `j`, which is then reported as identity at the origin. `seq` counts frames the driver received for that hand. `header.frame_id` = `airglove_<side>_wrist`. |
| `WristOrientation` | 18 / 19 | `raw[4]`: back-of-hand rotation (xyzw) aligned to the coordinate frame, as Spine sends it. It is not normalised and is in no world or ROS frame. Not a wrist pose; use it only with your own sensor-to-world alignment. |
| `DeviceStatus` | 3 + 14 | `left_connected`, `right_connected`; `spine_protocol` (3 for Spine 3.0.0, 0 before Spine answers the heartbeat); `spine_age` (seconds since the last heartbeat reply, −1 before the first). |
| `Alarm` | 13 | `code` (e.g. `RESTART`, `ATLAS_DEVICE_ERROR`); `side` is `SIDE_UNKNOWN=255` when Spine names no hand. |
| `Haptics` | 9 / 10 | `strength[5]` thumb..little: `OFF=0`, `WEAK=1`, `MEDIUM=2`, `STRONG=3` (clamped to 0..3). |
| `HapticsResult` | 11 / 12 | `success` is false when the glove is not connected or still busy with the previous command. |

## Installation

ROS 2 Jazzy, Ubuntu 24.04. The pip packages go into the system Python because colcon and rclpy run
on it; Ubuntu 24.04 marks that Python as externally managed (PEP 668), hence `--break-system-packages`.
numpy is pinned `<2` (Jazzy's system packages are built against numpy 1.x).

```bash
cd ~/ros2_ws/src && git clone https://github.com/whats-lab/Ros2_AirGlove_SDK.git airglove_ros2
pip install --break-system-packages -r airglove_ros2/requirements.txt  # airgloveclient_sdk, py_airglove_sdk
cd ~/ros2_ws && colcon build && source install/setup.bash
```

Driver only (no py_airglove_sdk): `pip install --break-system-packages -r airglove_ros2/airglove_driver/requirements.txt` and
`colcon build --packages-up-to airglove_driver`.

### Retargeting engines

`retarget` picks the hand config (default `dex:orca`):

| `retarget` | Engine | Needs | `robot_urdf` |
|---|---|---|---|
| `dex:<config>` (e.g. `dex:orca` (default), `dex:dg5f_s`, `dex:robotis`, `dex:allegro`; every hand config bundled with py_airglove_sdk) | DexPilot + posture prior (numpy/scipy) | — (included in `requirements.txt`) | the hand's URDF (`dex:orca`: `orca_hand_v2`, default) |

Each glove side uses the hand config of the same side (`<hand>_left` / `<hand>_right`). `robot_urdf` is a
hand folder of [RoboticsHandURDF_Assets](https://github.com/whats-lab/RoboticsHandURDF_Assets) (package
`dexhand_description`, resolved like `hand_view`'s `model`) or a URDF path (absolute or relative to that package,
`{side}` = left/right). For a hand of your own, set `retarget` to the path of its hand
config yaml (its `urdf:` is relative to the yaml) and `robot_urdf` to its URDF's absolute path.
DexPilot works from any URDF with a `configs/hands/<hand>_<side>.yaml` in py_airglove_sdk.

## Usage

```bash
ros2 launch airglove_retargeting retargeting.launch.py                 # driver + retargeting (right hand)
ros2 launch airglove_retargeting retargeting.launch.py hand_type:=both
ros2 launch airglove_retargeting retargeting.launch.py driver:=false   # retargeting only
ros2 launch airglove_driver driver.launch.py                           # driver only
ros2 launch airglove_retargeting retargeting.launch.py pair:=2         # Spine pair 2 (default 1)
ros2 launch airglove_driver driver.launch.py "pair:=[1,3]"            # several pairs: one driver for all ...
ros2 launch airglove_retargeting retargeting.launch.py pair:=3 retarget:=dex:robotis robot_urdf:=robotis_hx5_d20 driver:=false  # ... one retargeting per pair, any hand
ros2 run airglove_driver haptics_keyboard --ros-args -p side:=left     # haptics test (keys 0-3; -p pair:=2 for pair 2)
ros2 launch airglove_retargeting hand_view.launch.py gui:=false        # rviz (default: orca_hand_v2, right)
ros2 launch airglove_retargeting hand_view.launch.py model:=robotis_hx5_d20   # rviz for dex:robotis
ros2 launch airglove_retargeting hand_view.launch.py urdf:=/path/to/hand.urdf  # any URDF
ros2 run airglove_retargeting safety_gate --ros-args -p robot_description:="$(cat hand.urdf)"
```

### `hand_view`

- Shows one hand from `/airglove/pair{N}/joint_states` (`pair:=N`, default 1). `side` is the robot hand's side, the same
  as the glove's side.
- `hand_type:=both` publishes per hand on `/airglove/pair{N}/{side}_hand/joint_states`. To watch one of them, relay it
  (package `ros-jazzy-topic-tools`) and run `hand_view.launch.py gui:=false`:
  `ros2 run topic_tools relay /airglove/pair1/left_hand/joint_states /airglove/pair1/joint_states`
- `model` is any hand folder of `dexhand_description` (`orca_hand_v2`, `allegro_hand`, `tesollo_dg5f`, ...). In that
  folder it uses the first of `<model>_<side>.urdf`, `<model>.urdf`, `urdf/<side>.urdf`, or the only `*<side>.urdf`
  (also under `urdf/`). For folders with several variants per side, pass `urdf:=` (absolute or relative to
  `dexhand_description`, `{side}` = left/right).
- The hand folders need no install: py_airglove_sdk downloads them on first use into `~/.cache/py_airglove_sdk/`. The
  hand's original meshes are also downloaded once into the user cache; without them rviz shows no meshes.
- Relative mesh paths are rewritten to `file://` URIs. rviz (`rviz:=false` to skip it) uses one config whose fixed frame
  is the URDF's root link.

All hands can also be previewed in the browser at [whats-lab.github.io/Py_AirGlove_SDK](https://whats-lab.github.io/Py_AirGlove_SDK/).

### Pairs

`pair` picks the Spine pair to connect to (1 when omitted). `retargeting.launch.py` also takes the driver parameters
below (`pair`, `listen_port`, `spine_port`, `publish_hz`, `haptics_timeout`) when `driver:=true`.

Pairs that Spine sends to the same port (`listen_port`) share one driver, because only one process on the PC can receive
on a port. `driver.launch.py pair:=[1,3]` runs one node per pair (`airglove_driver_pair1`, `airglove_driver_pair3`). A
pair that fails to start is logged and skipped, and the others keep running. Pairs that Spine sends to different ports
(`--osc-pair-ports`) need one driver each.

Start one `retargeting.launch.py pair:=N driver:=false` per pair, each with its own `retarget` and `robot_urdf` (node
`airglove_retargeting_pair{N}`). A second driver, or a non-ROS AirGlove app, on the same port fails with
`bind ... failed`.

### Parameters

| Node | Parameters |
|---|---|
| `airglove_driver` | `pair` (1, or a list such as `[1,3]`), `listen_port` (4040), `spine_port` (4042), `publish_hz` (120, how often it checks for a new frame), `haptics_timeout` (1.0 s, 0 = off; keep above 0.3 s, haptics_keyboard's resend period) |
| `airglove_retargeting` | `hand_type` (`left`\|`right`\|`both`), `retarget` (`dex:orca`), `robot_urdf` (zero-fills non-retargeted joints), `pair` (1), `input_namespace` (empty = `/airglove/pair{N}`) |
| `safety_gate` | `robot_description` (required), `limits_override`, `timeout` (0.2 s), `output_hz` (100), `enable_deadman` (false) — sub `~/command_raw` → pub `~/command_safe`; srv `~/estop`, `~/reset`; sub `~/enable` |

`safety_gate` does not replace the hardware e-stop and motor limits. Make the gate the only publisher of the driver's command topic. With a ros2_control driver its command limits enforce position and velocity, and the gate adds watchdog, deadman and e-stop; with other drivers the gate also does the clamping.

## Compatibility

Spine **3.0.0** (OSC protocol 3) through AirGloveClient_SDK 1.0.0. Spine and `airglove_driver` must run
on the same machine. Spine 2.x is not supported. For Spine below 2.3.1 use tag `v0.1.0` of this
repository (`atlas_hand`, then named whatslab-ros2). Spine 2.3.x is not supported by any release.

Moving from 0.1.0 (`atlas_hand`):

| 0.1.0 | Now |
|---|---|
| `atlas_hand.launch.py` | `airglove_retargeting retargeting.launch.py` |
| haptics `Int32MultiArray` on `/{left,right}_hand/haptic`, `Empty` on `…/haptic/off` | `airglove_msgs/Haptics` on `/airglove/pair{N}/{left,right}/haptics` (all zeros = off) |
| `input_source:=meta_quest` (Quest hand input), human-hand TF | removed — publish `airglove_msgs/HandJoints` from your own bridge |
| `atlas_arm_teleop` / `arm_teleop.launch.py` | removed — stay on 0.1.0 |
| parameters `robot_config`, `server_port`, `osc_port` | `retarget`, `listen_port`; `osc_port` (Quest) removed |

## License

Licensed under the **주식회사 왓츠랩 (WHATs LAB Corp) Source Code License** (based on
CC BY-NC-ND 4.0) — source-available, non-commercial, no derivatives. See [LICENSE](LICENSE).

Copyright © 주식회사 왓츠랩 (WHATs LAB Corp). All rights reserved.
