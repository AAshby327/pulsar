import typing
import pathlib
import platform

SUPPORTED_PLATFORMS = ('win-x86_64', 'linux-x86_64', 'linux-arm_64')
PLATFORM_TYPE = typing.Literal['win-x86_64', 'linux-x86_64', 'linux-arm_64']
PLATFORM: PLATFORM_TYPE

if platform.system() == 'Windows':
    PLATFORM = 'win-x86_64'
elif platform.system() == 'Linux' and platform.machine() == 'x86_64':
    PLATFORM = 'linux-x86_64'
elif platform.system() == 'Linux' and platform.machine() == 'aarch64':
    PLATFORM = 'linux-arm_64'


_psr_init_file_path = pathlib.Path(__file__).resolve()

ROOT_DIR    = _psr_init_file_path.parent.parent.parent
CONFIG_DIR  = ROOT_DIR / 'config'
SRC_DIR     = ROOT_DIR / 'src'
BIN_DIR     = ROOT_DIR / 'bin'
DATA_DIR    = ROOT_DIR / 'data'
CACHE_DIR   = ROOT_DIR / '.cache'
STATE_DIR   = ROOT_DIR / '.state'
VENV_DIR    = ROOT_DIR / '.venv'

LIBRARY_PATH = SRC_DIR / 'pulsar/library'

UV_TOOL_DIR = DATA_DIR / 'uv/tools'
UV_PYTHON_INSTALL_DIR = DATA_DIR / 'uv/python'
UV_CACHE_DIR = CACHE_DIR / 'uv'
UV_EXECUTABLE = BIN_DIR / ('uv.exe' if PLATFORM == 'win-x86_64' else 'uv')


def main():
    import pulsar.cli
    pulsar.cli.app()


def activate():
    import os

    # Pulsar environment vars
    os.environ['PULSAR_ROOT_DIR']   = str(ROOT_DIR)
    os.environ['PULSAR_CONFIG_DIR'] = str(CONFIG_DIR)
    os.environ['PULSAR_SRC_DIR']    = str(SRC_DIR)
    os.environ['PULSAR_BIN_DIR']    = str(BIN_DIR)
    os.environ['PULSAR_DATA_DIR']   = str(DATA_DIR)
    os.environ['PULSAR_CACHE_DIR']  = str(CACHE_DIR)
    os.environ['PULSAR_STATE_DIR']  = str(STATE_DIR)
    os.environ['PULSAR_VENV_DIR']   = str(VENV_DIR)
    os.environ['PULSAR_PLATFORM']   = PLATFORM

    # XDG for portable apps
    os.environ['XDG_CONFIG_HOME']   = str(CONFIG_DIR)
    os.environ['XDG_CACHE_HOME']    = str(CACHE_DIR)
    os.environ['XDG_DATA_HOME']     = str(DATA_DIR)
    os.environ['PATH'] = f'{BIN_DIR}:{os.environ['PATH']}'

    # UV environment variables
    os.environ['UV_TOOL_DIR']       = str(UV_TOOL_DIR)
    os.environ['UV_PYTHON_INSTALL_DIR'] = str(UV_PYTHON_INSTALL_DIR)
    os.environ['UV_CACHE_DIR']      = str(UV_CACHE_DIR)
