import os
import re
import xml.etree.ElementTree as ET
from glob import glob

from py_airglove_sdk.paths import hands_dir, mesh_urdf, models_root

_MESH_FILENAME = re.compile(r'(<mesh\b[^>]*?\bfilename=)(["\'])(.*?)\2')


def description_share() -> str:
    return models_root()


def description_env() -> dict:
    """Return the AMENT_PREFIX_PATH that lets rviz resolve package://dexhand_description."""
    models_root()
    paths = [hands_dir(), os.environ.get('AMENT_PREFIX_PATH', '')]
    return {'AMENT_PREFIX_PATH': os.pathsep.join(p for p in paths if p)}


def find_hand_urdf(share: str, model: str, side: str) -> str:
    folder = os.path.join(share, model)
    names = (f'{model}_{side}.urdf', f'{model}.urdf', os.path.join('urdf', f'{side}.urdf'))
    for path in (os.path.join(folder, name) for name in names):
        if os.path.isfile(path):
            return path
    sided = sorted(glob(os.path.join(folder, f'*{side}.urdf')))
    sided += sorted(glob(os.path.join(folder, 'urdf', f'*{side}.urdf')))
    if sided:
        return sided[0] if len(sided) == 1 else ''
    files = sorted(os.path.basename(p) for p in glob(os.path.join(folder, '*.urdf')))
    plain = [n for n in files if 'left' not in n and 'right' not in n]
    plain = [n for n in plain if not n.endswith('_glb.urdf')] or plain
    return os.path.join(folder, plain[0]) if len(plain) == 1 else ''


def resolve_urdf(spec: str, side: str, meshes: bool = False) -> str:
    if not spec:
        return ''
    if spec.endswith('.urdf'):
        path = spec.replace('{side}', side)
        if os.path.isabs(path):
            return path
        path = os.path.join(description_share(), path)
    else:
        path = find_hand_urdf(description_share(), spec, side)
    return mesh_urdf(path) if meshes and path else path


def absolute_mesh_uris(xml: str, base_dir: str) -> str:
    def rewrite(m):
        name = m.group(3)
        if '://' in name:
            return m.group(0)
        path = os.path.normpath(os.path.join(base_dir, name))
        return f'{m.group(1)}{m.group(2)}file://{path}{m.group(2)}'

    return _MESH_FILENAME.sub(rewrite, xml)


def root_link(xml: str) -> str:
    robot = ET.fromstring(xml)
    children = {j.find('child').get('link') for j in robot.findall('joint')}
    names = [link.get('name') for link in robot.findall('link')]
    return next(n for n in names if n not in children)
