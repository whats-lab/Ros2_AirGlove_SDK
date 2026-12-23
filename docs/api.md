# API reference

<p><b>English</b> | <a href="api.ko.md">한국어</a></p>

Applies to Spine 3.0.0, airgloveclient_sdk 1.0.0 and py_airglove_sdk 1.0.0.

- [Topics](#topics)
- [Messages](#messages)
- [Nodes](#nodes)
- [Launch files](#launch-files)
- [Python helpers](#python-helpers)

## Topics

`{N}` is the Spine pair (`pair` parameter, default 1). `{side}` is `left` or `right`.

| Topic | Type | Publisher → subscriber | QoS |
|---|---|---|---|
| `/airglove/pair{N}/{side}/joints` | `airglove_msgs/HandJoints` | driver → | best effort, depth 1 |
| `/airglove/pair{N}/{side}/wrist` | `airglove_msgs/WristOrientation` | driver → | best effort, depth 1 |
| `/airglove/pair{N}/status` | `airglove_msgs/DeviceStatus` | driver →, 1 Hz | reliable, depth 10 |
| `/airglove/pair{N}/alarm` | `airglove_msgs/Alarm` | driver → | reliable, depth 10 |
| `/airglove/pair{N}/{side}/haptics` | `airglove_msgs/Haptics` | → driver | reliable, depth 10 |
| `/airglove/pair{N}/{side}/haptics_result` | `airglove_msgs/HapticsResult` | driver → | reliable, depth 10 |
| `/airglove/pair{N}/joint_states` | `sensor_msgs/JointState` | retargeting → (`hand_type` `left` or `right`) | reliable, depth 10 |
| `/airglove/pair{N}/{side}_hand/joint_states` | `sensor_msgs/JointState` | retargeting → (`hand_type:=both`) | reliable, depth 10 |

Subscribe to `joints` and `wrist` with a best-effort QoS; a reliable subscriber receives nothing.

## Messages

Package `airglove_msgs`. Every message except `Haptics` carries `pair`. `header.stamp` is the time
the driver received the value; Spine sends no timestamps. Side constants: `SIDE_LEFT=0`,
`SIDE_RIGHT=1`, and in `Alarm` also `SIDE_UNKNOWN=255`.

### HandJoints

Spine OSC messages 1 (left) and 2 (right).

| Field | Type | Meaning |
|---|---|---|
| `header` | `std_msgs/Header` | `frame_id` = `airglove_{side}_wrist` |
| `side` | `uint8` | |
| `pair` | `uint32` | |
| `seq` | `uint32` | frames the driver received for this hand |
| `joints` | `float32[208]` | 26 joints × `[qx qy qz qw px py pz radius]` (`JOINT_COUNT=26`, `JOINT_FIELDS=8`) |
| `valid` | `bool[26]` | false if Spine sent a non-finite value; that joint is then identity at the origin |

- **Joint order:** OpenXR (`PALM`, `WRIST`, `THUMB_METACARPAL` … `LITTLE_TIP`).
- **Pose frame:** Each pose is relative to the wrist (`WRIST` is identity), in metres.
- **Axes:** OpenXR hand-joint axes on both hands: −Z along the bone towards the fingertip, +Y on the back of the hand.

### WristOrientation

Spine OSC messages 18 (left) and 19 (right).

| Field | Type | Meaning |
|---|---|---|
| `header`, `side`, `pair`, `seq` | | as in `HandJoints` |
| `raw` | `float32[4]` | back-of-hand IMU quaternion as Spine sends it |

`raw` is the sensor's `[w, x, y, z]` reordered to `[y, x, z, −w]`, not normalised. It is in no world
or ROS frame and is not a wrist pose. Use it only with your own sensor-to-world alignment.

### DeviceStatus

Spine OSC messages 3 and 14.

| Field | Type | Meaning |
|---|---|---|
| `header`, `pair` | | |
| `left_connected`, `right_connected` | `bool` | glove connected to Spine |
| `spine_protocol` | `int32` | 3 for Spine 3.0.0; 0 until Spine answers the heartbeat |
| `spine_age` | `float32` | seconds since the last heartbeat reply; −1 before the first |

`spine_protocol` 0 and `spine_age` −1 while Spine is running mean that `listen_port` is not the port
Spine sends this pair to.

### Alarm

Spine OSC message 13.

| Field | Type | Meaning |
|---|---|---|
| `header`, `pair` | | |
| `code` | `string` | e.g. `RESTART`, `ATLAS_DEVICE_ERROR` |
| `side` | `uint8` | `SIDE_UNKNOWN` when Spine names no hand |

### Haptics

Spine OSC messages 9 (left) and 10 (right). The side comes from the topic.

| Field | Type | Meaning |
|---|---|---|
| `strength` | `uint8[5]` | thumb, index, middle, ring, little: `OFF=0`, `WEAK=1`, `MEDIUM=2`, `STRONG=3`; values above 3 are clamped |

### HapticsResult

Spine OSC messages 11 (left) and 12 (right).

| Field | Type | Meaning |
|---|---|---|
| `header`, `pair`, `side` | | |
| `success` | `bool` | false if the glove is not connected or still busy with the previous command |

## Nodes

### airglove_driver

Executable `airglove_driver` (package `airglove_driver`). One process serves one or more pairs and runs
one node per pair, named `airglove_driver_pair{N}`. Each node publishes and subscribes to the topics of
its pair listed above.

| Parameter | Default | Meaning |
|---|---|---|
| `pair` | `1` | a pair (`2`) or a list (`[1,3]`) |
| `listen_port` | `4040` | UDP port Spine sends these pairs to (Spine `--osc-pair-ports`; 4040 when not set) |
| `spine_port` | `4042` | UDP port Spine listens on |
| `publish_hz` | `120.0` | how often the node checks for a new frame |
| `haptics_timeout` | `1.0` | seconds without a haptics command before the node sends zeros; `0` disables it. Keep it above 0.3 s if you use `haptics_keyboard` |

These parameters apply to every pair in the process, so all its pairs must arrive on the same
`listen_port`. Pairs that Spine sends to different ports need one driver each.

**Startup errors.**
- An invalid `pair` (below 1, empty, or duplicated) stops the whole process.
- If the client for one pair fails to start, that pair is logged and skipped.
- If no pair starts, the process exits.
- The client fails with `bind ... failed` if another process already receives on `listen_port`.

**Haptics.** Spine has no "vibrate for N seconds" command, so the driver turns haptics off by sending zeros:
- **When it sends zeros:**
  - after `haptics_timeout` without a command
  - when no node publishes on that haptics topic for two checks in a row (checked every second)
  - when the driver exits
- **Retries:** A stop is sent at least twice, 0.2 s apart, and resent until Spine reports `success`,
  for up to 5 s.
- **Repeated zeros:** Zeros repeated by a publisher are not forwarded again.

### haptics_keyboard

Executable `haptics_keyboard` (package `airglove_driver`), node `airglove_haptics_keyboard`. It sets all
five fingers on one hand from the keyboard:
- keys `0`–`3` set the level
- `q` or Ctrl-D quits

While the level is above 0 it resends the command every 0.3 s. It sends zeros on exit.

| Parameter | Default | Meaning |
|---|---|---|
| `side` | `left` | `left` or `right` |
| `pair` | `1` | |

### airglove_retargeting

Executable `airglove_retargeting` (package `airglove_retargeting`). The node is named
`airglove_retargeting` (`airglove_retargeting_pair{N}` when started from `retargeting.launch.py`).

| Parameter | Default | Meaning |
|---|---|---|
| `hand_type` | `right` | `left`, `right` or `both` |
| `retarget` | `dex:orca` | `dex:<hand>` (e.g. `dex:orca`, `dex:dg5f_s`, `dex:robotis`, `dex:allegro`) or a hand config yaml path |
| `robot_urdf` | `orca_hand_v2` | hand folder in the hand models (RoboticsHandURDF_Assets) or URDF path (absolute or relative to the hand models folder; `{side}` is replaced) |
| `pair` | `1` | sets the output topic, and the input topic when `input_namespace` is empty |
| `input_namespace` | `''` | subscribes to `{input_namespace}/{side}/joints`; empty means `/airglove/pair{N}` |

- **Topics:** It subscribes to `HandJoints` on `{input_namespace}/{side}/joints` and publishes
  `JointState` (names and positions) on the topics above.
- **Output joints:** The output lists every non-fixed joint of the `robot_urdf` hand. Joints the engine
  does not drive are 0. If no matching URDF is found, only the driven joints are published.
- **Skipped frames:** Frames with no valid joint are skipped. So are frames the engine fails on; those
  are logged once a second.

### safety_gate

Executable `safety_gate` (package `airglove_retargeting`), node `safety_gate`. It filters joint commands
at `output_hz`.

| Parameter | Default | Meaning |
|---|---|---|
| `robot_description` | required | URDF XML; joint limits are read from it |
| `limits_override` | `''` | YAML `{joint: {lower, upper, velocity}}`; can only tighten URDF limits |
| `timeout` | `0.2` | seconds without a command before output holds the last position |
| `output_hz` | `100.0` | output rate |
| `enable_deadman` | `false` | output moves only while `~/enable` is true |

| Interface | Type | Meaning |
|---|---|---|
| `~/command_raw` (sub) | `sensor_msgs/JointState` | desired positions |
| `~/command_safe` (pub) | `sensor_msgs/JointState` | positions clamped to limits and velocity-limited |
| `~/enable` (sub, deadman only) | `std_msgs/Bool` | deadman switch |
| `~/estop` (srv) | `std_srvs/Trigger` | latch e-stop: hold the last position until reset |
| `~/reset` (srv) | `std_srvs/Trigger` | release e-stop; motion resumes velocity-limited |

Nothing is published before the first command. Joints without URDF limits hold their last value
(0 at start).

## Launch files

### airglove_driver/driver.launch.py

Starts `airglove_driver`. Arguments: `pair` (`1`), `listen_port` (`4040`), `spine_port` (`4042`),
`publish_hz` (`120.0`), `haptics_timeout` (`1.0`), as in the node parameters.

### airglove_retargeting/retargeting.launch.py

Starts `airglove_retargeting` as `airglove_retargeting_pair{N}`, and optionally the driver for the same pair.

| Argument | Default | Meaning |
|---|---|---|
| `hand_type`, `retarget`, `robot_urdf`, `input_namespace` | as the node | |
| `pair` | `1` | a single pair; start one launch per pair |
| `driver` | `true` | also start `driver.launch.py` for this pair |
| `listen_port`, `spine_port`, `publish_hz`, `haptics_timeout` | as the driver | used when `driver:=true` |

### airglove_retargeting/hand_view.launch.py

Shows the retargeting output on a robot-hand model: `robot_state_publisher`, `joint_state_publisher_gui` and rviz.

| Argument | Default | Meaning |
|---|---|---|
| `model` | `orca_hand_v2` | hand folder in the hand models |
| `side` | `right` | robot-hand side; same as the glove side |
| `pair` | `1` | shows `/airglove/pair{N}/joint_states` |
| `urdf` | `''` | URDF path instead of `model` (absolute or relative to the hand models folder; `{side}` is replaced) |
| `gui` | `true` | joint sliders; set `false` to show live retargeting |
| `rviz` | `true` | start rviz |

- **URDF search in `model`:** The first match of `<model>_<side>.urdf`, `<model>.urdf`,
  `urdf/<side>.urdf`, then the only `*<side>.urdf`.
- **Hand models and meshes:** py_airglove_sdk downloads them into `~/.cache/py_airglove_sdk/` on first
  use. If the mesh download fails, rviz shows no meshes.
- **`hand_type:=both`:** To view one hand, relay its topic, e.g. with `topic_tools`:
  `ros2 run topic_tools relay /airglove/pair1/left_hand/joint_states /airglove/pair1/joint_states`.

## Python helpers

`airglove_driver.topics` builds the topic names, so other nodes do not hard-code them.

| Name | Value |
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
