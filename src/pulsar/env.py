import os
import typing
import pathlib

SUPPORTED_PLATFORMS = ('win-x86_64', 'linux-x86_64', 'linux-arm_64')
PLATFORM_TYPE = typing.Literal['win-x86_64', 'linux-x86_64', 'linux-arm_64']
PLATFORM: PLATFORM_TYPE = os.environ['PLATFORM']

ROOT_DIR =      pathlib.Path(os.environ['PULSAR_ROOT'])
CONFIG_DIR =    pathlib.Path(os.environ['PULSAR_CONFIG_DIR'])
SRC_DIR =       pathlib.Path(os.environ['PULSAR_SRC_DIR'])
BIN_DIR =       pathlib.Path(os.environ['PULSAR_BIN_DIR'])
DATA_DIR =      pathlib.Path(os.environ['PULSAR_DATA_DIR'])
CACHE_DIR =     pathlib.Path(os.environ['PULSAR_CACHE_DIR'])
STATE_DIR =     pathlib.Path(os.environ['PULSAR_STATE_DIR'])
VENV_DIR =      pathlib.Path(os.environ['PULSAR_VENV_DIR'])

LIBRARY_PATH = SRC_DIR / 'pulsar/library'

UV_EXECUTABLE = BIN_DIR / ('uv.exe' if PLATFORM == 'win-x86_64' else 'uv')