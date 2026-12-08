import typer
import typer.rich_utils
from rich.console import Console

stdout_console = Console()
stderr_console = Console(stderr=True)

# Force typer to use pulsar consoles
typer.rich_utils._get_rich_console = lambda stderr=False: \
    stderr_console if stderr else stdout_console