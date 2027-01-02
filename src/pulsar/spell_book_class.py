import typing

import typer

class Bindable[**P, R]:

    func: typing.Callable[P, R]


    def __init__(self, func: typing.Callable[P, R] = None):
        self.func = func


    def bind(self, func: typing.Callable[P, R]) -> typing.Self:
        self.func = func
        return self


    def is_bound(self) -> bool:
        return self.func is not None


    def __call__(self, *args: P.args, **kwargs: P.kwargs):
        assert callable(self.func)
        return self.func(*args, **kwargs)


class SpellBook:
    name: str
    dependencies: set[SpellBook]

    is_installed: Bindable[[], bool]

    installer: Bindable[[], None]
    uninstaller: Bindable[[], None]

    spells: dict[str, typer.Typer]


    registry = dict[str, 'SpellBook']()

    def __hash__(self):
        return hash(self.name)


    def __init__(
            self,
            name: str,
            dependencies: set[SpellBook] | None = None,
    ):
        self.name = name
        self.dependencies = dependencies \
        if dependencies is not None else set()

        self.is_installed = Bindable(lambda: True)

        self.installer = Bindable()
        self.uninstaller = Bindable()

        self.spells = dict()

        assert self.name not in self.registry
        self.registry[self.name] = self


    def activate(self):
        pass
    

    def typer(
            self,
            name: str | None = None,
            invoke_without_command: bool = False,
            no_args_is_help: bool = True,
            callback: typing.Callable | None = None,
            result_callback: typing.Callable | None = None,
            help: str | None = None,
            epilog: str | None = None,
            short_help: str | None = None,
            add_help_option: bool = True,
            hidden: bool = False,
            suggest_commands: bool = False,

    ) -> typer.Typer:
        spell = typer.Typer(
            name=name,
            invoke_without_command=invoke_without_command,
            no_args_is_help=no_args_is_help,
            callback=callback,
            result_callback=result_callback,
            help=help,
            epilog=epilog, 
            short_help=short_help,
            add_help_option=add_help_option,
            hidden=hidden,
            suggest_commands=suggest_commands,
            rich_markup_mode='rich',
            pretty_exceptions_show_locals=True,
        )
        self.spells[spell.info.name] = spell
        return spell


    def command(
            self,
            name: str | None = None,
            no_args_is_help: bool = True,
            result_callback: typing.Callable | None = None,
            help: str | None = None,
            epilog: str | None = None,
            short_help: str | None = None,
            add_help_option: bool = True,
            hidden: bool = False,
    ) -> typing.Callable[[typing.Callable], typer.Typer]:
        
        def decorator(func):
            spell = typer.Typer(
                name=name,
                no_args_is_help=no_args_is_help,
                result_callback=result_callback,
                help=help,
                epilog=epilog,
                short_help=short_help,
                add_help_option=add_help_option,
                hidden=hidden,

                callback=func,
            )

            self.spells[spell.info.name] = spell
            return spell

        return decorator
