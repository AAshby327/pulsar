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

UV_EXECUTABLE = BIN_DIR / ('uv.exe' if PLATFORM == 'win-x86_64' else 'uv')

def main():
    import pulsar.cli
    pulsar.cli.app()