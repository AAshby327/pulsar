# # Set $SHELL for ratty
if $PULSAR_PLATFORM == 'win-x86_64':
    $SHELL = p'$PULSAR_VENV_DIR' / 'Scripts/xonsh.exe'
else:
    $SHELL = p'$PULSAR_VENV_DIR' / 'bin/xonsh'

# # Move to spell book activate function when implemented
$ZELLIJ_CONFIG_DIR = p'$PULSAR_CONFIG_DIR' / 'zellij/'

# Xonsh settings
xontrib load coreutils
$XONSH_SHOW_TRACEBACK = True

import pulsar.cli
import pulsar.xonsh_utils

pulsar.xonsh_utils.register_typer(pulsar.cli.app, 'pulsar')
pulsar.xonsh_utils.register_typer(pulsar.cli.app, 'psr')