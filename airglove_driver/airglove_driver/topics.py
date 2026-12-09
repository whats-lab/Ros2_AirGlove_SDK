SIDES = ('left', 'right')
NAMESPACE = '/airglove'
DEFAULT_PAIR = 1


def namespace(pair: int = DEFAULT_PAIR) -> str:
    return f'{NAMESPACE}/pair{pair}'


def joints_topic(side: str, pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/{side}/joints'


def wrist_topic(side: str, pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/{side}/wrist'


def haptics_topic(side: str, pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/{side}/haptics'


def haptics_result_topic(side: str, pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/{side}/haptics_result'


def status_topic(pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/status'


def alarm_topic(pair: int = DEFAULT_PAIR) -> str:
    return f'{namespace(pair)}/alarm'


def wrist_frame(side: str) -> str:
    return f'airglove_{side}_wrist'
