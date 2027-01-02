from pulsar.spell_book_class import SpellBook

# TODO: loop through import all and keep track of errors so its still workable
import pulsar.library.xonsh
import pulsar.library.ratty
import pulsar.library.zellij

def exists(name: str) -> bool:
    return name in SpellBook.registry

def get(name: str) -> SpellBook:
    if name not in SpellBook.registry:
        raise KeyError(f"{name} not in book shelf")

    return SpellBook.registry[name]
