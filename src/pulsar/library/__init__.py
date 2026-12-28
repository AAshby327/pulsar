import typing

if typing.TYPE_CHECKING:
    from pulsar.spell_book_class import SpellBook

book_shelf: dict[str, SpellBook] = dict()

def import_all():

    import pathlib
    import importlib

    lib_path = pathlib.Path(__file__).parent

    for item in lib_path.iterdir():

        if item.is_file() and item.suffix == '.py':
            importlib.import_module(f'pulsar.library.{item.stem}')

        if item.is_dir() and (item/'__init__.py').exists():
            importlib.import_module(f'pulsar.library.{item.name}')
