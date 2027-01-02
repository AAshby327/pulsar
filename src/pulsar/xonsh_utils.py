import pathlib

import typer

from pulsar.cli import stderr_console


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


