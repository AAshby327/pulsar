import pathlib

import psutil

def kill_exe(path: pathlib.Path, confirm: bool = False):

    procs = list[psutil.Process]()
    path = path.resolve()

    for proc in psutil.process_iter(['pid', 'exe']):
        exe_info = proc.info.get('exe')

        if not isinstance(exe_info, str):
            continue

        exe_path = pathlib.Path(exe_info)

        if exe_path == path \
        or exe_path.is_relative_to(path):
            procs.append(proc)

    if len(procs) == 0:
        return []

    if not confirm:
        from rich.panel import Panel
        import typer

        from pulsar.cli import stderr_console
        stderr_console.print(Panel(
            '\n'.join(str(proc) for proc in procs),
            title="Processes",
            title_align='left',
            expand=True,
        ))
        if not typer.confirm("Are you sure you want to kill these processes?", err=True):
            return []

    failed_terminations = []

    for proc in procs:
        try:
            proc.terminate()

        except psutil.NoSuchProcess:
            continue

        except psutil.AccessDenied:
            failed_terminations.append(proc)
            continue

    # Give message for failed terminations




        
