import platform
import pathlib

if platform.system() == 'Windows':
    $PLATFORM = 'win-x86_64'
elif platform.system() == 'Linux' and platform.machine() == 'x86_64':
    $PLATFORM = 'linux-x86_64'
elif platform.system() == 'Linux' and platform.machine() == 'aarch64':
    $PLATFORM = 'linux-arm_64'

rc_script = pathlib.Path(__file__).resolve()

# Pulsar vars
$PULSAR_ROOT = rc_script.parent.parent.parent
$PULSAR_CONFIG_DIR  = $PULSAR_ROOT / 'config'
$PULSAR_SRC_DIR     = $PULSAR_ROOT / 'src'
$PULSAR_BIN_DIR     = $PULSAR_ROOT / 'bin'
$PULSAR_DATA_DIR    = $PULSAR_ROOT / 'data'
$PULSAR_CACHE_DIR   = $PULSAR_ROOT / '.cache'
$PULSAR_STATE_DIR   = $PULSAR_ROOT / '.state'
$PULSAR_VENV_DIR    = $PULSAR_ROOT / '.venv'

# XDG directories for portable apps
$XDG_CONFIG_HOME    = $PULSAR_CONFIG_DIR
$XDG_CACHE_HOME     = $PULSAR_CACHE_DIR
$XDG_DATA_HOME      = $PULSAR_DATA_DIR
$PATH.append($PULSAR_BIN_DIR)

# Set $SHELL for ratty
if $PLATFORM == 'win-x86_64':
    $SHELL = $PULSAR_VENV_DIR / 'Scripts/xonsh.exe'
else:
    $SHELL = $PULSAR_VENV_DIR / 'bin/xonsh'

# Move to spell book activate function when implemented
$ZELLIJ_CONFIG_DIR = $PULSAR_CONFIG_DIR / 'zellij/'

# Xonsh settings
xontrib load coreutils
$XONSH_SHOW_TRACEBACK = True

import pulsar.cli as cli
cli.activate()
    