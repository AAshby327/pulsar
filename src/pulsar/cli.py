import sys
import typing
import pathlib
import multiprocessing

import typer

from pulsar import env, library
from pulsar.console import stdout_console, stderr_console
from pulsar.spell_book_class import SpellBook

library.import_all()

ASCII_ART = \
r'''
      :::::::::  :::    ::: :::        ::::::::      :::     :::::::::
     :+:    :+: :+:    :+: :+:       :+:    :+:   :+: :+:   :+:    :+:
    +:+    +:+ +:+    +:+ +:+       +:+         +:+   +:+  +:+    +:+
   +#++:++#+  +#+    +:+ +#+       +#++:++#++ +#++:++#++: +#++:++#:
  +#+        +#+    +#+ +#+              +#+ +#+     +#+ +#+    +#+
 #+#        #+#    #+# #+#       #+#    #+# #+#     #+# #+#    #+#
###         ########  ########## ########  ###     ### ###    ###
'''


def register_typer(app: typer.Typer, name: str | None = None):
    if name is None:
        name = app.info.name

    def _xonsh_func(args: list[str]):

        from typer import rich_utils
        from typer._click import exceptions as click_exc

        try:
            result = app(args=args, prog_name=name, standalone_mode=False)
        except click_exc.ClickException as e:
            # Usage errors etc. propagate when standalone_mode=False; format them
            # like Typer does instead of letting xonsh dump a thread traceback.
            rich_utils.rich_format_error(e)
            return e.exit_code
        except Exception:
            stderr_console.print_exception(show_locals=True)
            return 1

        # if result is not None:
        #     stdout_console.print(result)
        return result


    _xonsh_func.__name__ = name
    from xonsh.built_ins import XSH
    XSH.aliases.register(
        XSH.aliases.unthreadable(       # Make sure function is run on the main thread
            XSH.aliases.uncapturable(
                _xonsh_func
            )
        )
    )


def unregister_alias(name: str):
    from xonsh.built_ins import XSH
    del XSH.aliases[name]


def source(*files: str | pathlib.Path):
    from xonsh.built_ins import XSH
    if XSH.env is None:
        raise EnvironmentError("Trying to source outside of a xonsh session")

    from xonsh.aliases import source_alias_fn
    source_alias_fn(list(str(f) for f in files))


lock_file = env.ROOT_DIR / 'uv.lock'


app = typer.Typer(
    name='pulsar',
    help="Pulsar - Arcane Package Manager",
    rich_markup_mode='rich',
    invoke_without_command=True,
    pretty_exceptions_show_locals=True,
    add_completion=False,
)


@app.callback()
def main_callback(
    ctx: typer.Context,
    display_banner: bool = typer.Option(True, '--banner/--no-banner', help="Show ASCII banner."),
    show_version: bool = typer.Option(False, '--version', help="Show pulsar version and exit.")
):
    if ctx.invoked_subcommand is None:

        if show_version:
            return version()

        if display_banner:
            stderr_console.print(ASCII_ART, style='bold blue', markup=False, highlight=False)
            stderr_console.print(
                "By Andrew Ashby\n",
                style='dim'
            )

        stderr_console.print("[bold]Usage:[/bold] pulsar [COMMAND] [OPTIONS]\n")
        stderr_console.print("Run [bold][sky]pulsar --help[/bold][/sky] for more information.\n")


@app.command()
def activate():
    """Load pulsar modules and register xonsh aliases."""
    import importlib
    
    for name, module in list(sys.modules.items()):
        if name.startswith('pulsar'):
            importlib.reload(module)

    library.import_all()

    register_typer(app, 'pulsar')
    register_typer(app, 'psr')


@app.command()
def install(
    spell_books: list[str] = typer.Argument(None, help="The names of the spell books to install."),
    exclude: list[str] = typer.Option(None, '--exclude', '-e', help="Spell books to exclude."),
    reinstall: bool = typer.Option(False, '--reinstall', '-r', help="Uninstall packages before installing."),
    refresh_cache: bool = typer.Option(False, '--refresh', '-c', help="Refresh cached data."),
    worker_count: int = typer.Option(multiprocessing.cpu_count(), '--workers' '-w', help="The number of goblins to use for concurrent installs."),
    connection_count: int = typer.Option(64, '--connections', help="The number of download connections to use."),
    confirm: bool = typer.Option(False, '--yes', '-y', help="Skip confirmation.")
):

    to_install = set[SpellBook]()
    to_exclude = set[SpellBook]()

    if spell_books is not None:
        for name in spell_books:
            if name not in library.book_shelf:
                stderr_console.print(f"[red][bold]Error:[/bold] {name} not found in library")
                return 1

            to_install.add(library.book_shelf[name])

    if exclude is not None:
        for name in exclude:
            if name not in library.book_shelf:
                stderr_console.print(f"[red][bold]Error:[/bold] {name} not found in library")
                return 1

            sb = library.book_shelf[name]

            if sb in to_install:
                stderr_console.print(f"[red][bold]Error:[/bold] Install and exclude {name}... what?[/red]")
                return 1

            to_exclude.add(sb)

    if not confirm:
        install_list = list[SpellBook]()
        reinstall_list = list[SpellBook]()
        included_deps = dict[SpellBook, set[SpellBook]]() # Dependency -> Dependants
        excluded_deps = dict[SpellBook, set[SpellBook]]() # Dependency -> Dependants

        for sb in to_install:

            if not sb.is_installed():
                install_list.append(sb)
            else:
                if reinstall:
                    reinstall_list.append(sb)
                continue

            for dep in sb.dependencies:
                if dep in to_install or dep.is_installed():
                    continue

                if dep in to_exclude:
                    if dep not in excluded_deps:
                        excluded_deps[dep] = set()
                    excluded_deps[dep].add(sb)

                else:
                    if dep not in included_deps:
                        included_deps[dep] = set()
                    included_deps[dep].add(sb)

        from rich.panel import Panel

        # TODO: Add panel for skipped installs

        if len(install_list) > 0:
            stderr_console.print(Panel(
                '\n'.join(sb.name for sb in install_list),
                title="Installing",
                title_align='left',
                border_style='green',
            ))

        if len(reinstall_list) > 0:
            stderr_console.print(Panel(
                '\n'.join(sb.name for sb in reinstall_list),
                title="Reinstalling",
                title_align='left',
                border_style='yellow',
            ))

        if len(included_deps) > 0:

            panel_text = '\n'.join(
                f"{dep.name} [dim]({', '.join(dependants)})[/dim]"
                for dep, dependants in included_deps.items()
            )

            stderr_console.print(Panel(
                panel_text,
                title="Included Dependencies",
                title_align='left',
                border_style='blue',
            ))

        if len(excluded_deps) > 0:

            panel_text = '\n'.join(
                f"{dep} [dim]({', '.join(dependants)})[/dim]"
                for dep, dependants in excluded_deps.items()
            ) 
            + "\n[red][bold]WARNING:[/bold] These books are marked " \
            "as dependencies of books to be installed." \
            "\n[bold]INSTALL MAY FAIL[/bold][/red]"

            stderr_console.print(Panel(
                panel_text,
                title="Excluded Dependencies",
                title_align='left',
                border_style='red',
            ))

        if not typer.confirm("Proceed?", default=True, err=True):
            stderr_console.print("Canceled.")
            return 1

    from pulsar import summoning_circle

    summoning_circle.install(
        spell_books=to_install,
        exclude=to_exclude,
        reinstall=reinstall,
        refresh_cache=refresh_cache,
        workers=worker_count,
        connections=connection_count,
    )




    # import pulsar.library
    # import pulsar.summoning_circle

    # pulsar.library.import_all()

    # to_be_installed = dict[str, SpellBook]()
    # to_be_excluded = dict[str, SpellBook]()

    # already_installed = dict[str, SpellBook]()
    # included_dependencies = dict[str, SpellBook]()
    # excluded_dependencies = dict[str, SpellBook]()

    # if exclude is None:
    #     exclude = []

    # if spell_books is not None:
    #     for name in spell_books:
    #         if name not in pulsar.library.book_shelf:
    #             raise KeyError(f"{name} is not a spell book in the pulsar library")

    #         sb = pulsar.library.book_shelf[name]

    #         if sb.is_installed():
    #             already_installed[name] = sb
    #         else:
    #             to_be_installed[name] = sb

    # for name in exclude:
    #     if name in to_be_installed:
    #         stderr_console.print(f"[red][bold]Error:[/bold] Install and exclude {name}... what?[/red]")
    #         return

    #     sb = pulsar.library.book_shelf[name]

    #     if sb.is_installed():
    #         already_installed[name] = sb
    #     else:
    #         to_be_excluded[name] = sb

    # for sb in list(to_be_installed.values()):
    #     for dep in sb.dependencies:

    #         if dep.is_installed():
    #             if dep.name in exclude:
    #                 already_installed[dep.name] = dep
    #         elif dep.name in exclude:
    #             excluded_dependencies[dep.name] = dep
    #         else:
    #             included_dependencies[dep.name] = dep


    # if len(to_be_installed) == 0:
    #     stderr_console.print("All packages are already installed.")
    #     return

    # if not confirm:

    #     stderr_console.print("[bold green]Installing: [/bold green]")

    #     for name in to_be_installed:
    #         stderr_console.print(f"  {name}")

    #     if len(included_dependencies) > 0:
    #         stderr_console.print("\n[bold]Including dependencies:[/bold]")

    #         for name in included_dependencies:
    #             stderr_console.print(f"  {name}")

    #     if len(already_installed) > 0:
    #         stderr_console.print("\n[bold]Skipping (already installed):[/bold]")

    #         for name in already_installed:
    #             stderr_console.print(f"  {name}")

    #     if len(excluded_dependencies):
    #         stderr_console.print("\n[bold yellow]Excluding:[/bold yellow]")

    #         for name in excluded_dependencies:
    #             stderr_console.print(f"  {name}")

    #         stderr_console.print("[yellow][bold]WARNING:[/bold] " \
    #         "These books are marked as dependencies of one or more packages to be installed.")
    #         stderr_console.print(f"[bold yellow]THE INSTALL MAY FAIL[/bold yellow]")

    #     if not typer.confirm("\nProceed?", default=True, err=True):
    #         stderr_console.print("Canceled.")
    #         return

    # pulsar.summoning_circle.install(
    #     spell_books=to_be_installed.values(),
    #     exclude=to_be_excluded.values(),
    #     reinstall=reinstall,
    #     refresh_cache=refresh_cache,
    #     workers=worker_count,
    #     connections=connection_count,
    # )



@app.command(
    context_settings={
        "allow_extra_args": True, 
        "ignore_unknown_options": True,
    }, 
    add_help_option=False,
)
def uv(ctx: typer.Context):
    """
    Shortcut to the pulsar project environment
    """
    import subprocess
    subprocess.run(
        [
            str(env.UV_EXECUTABLE),
            '--project', str(env.ROOT_DIR),
        ] + ctx.args,
    )


@app.command(
    hidden=True
)
def version() -> str:
    """
    Display pulsar version
    """

    import tomllib

    pyproject_path = env.ROOT_DIR / 'pyproject.toml'
    assert pyproject_path.exists()

    with open(pyproject_path, 'rb') as f:
        data = tomllib.load(f)

    version_str = data.get('project', {}).get('version', 'unknown')
    return f'pulsar {version_str}'


if __name__ == '__main__':
    app()
