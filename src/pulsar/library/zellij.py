import pulsar
from pulsar import summoning_circle
from pulsar.spell_book_class import SpellBook

VERSION = 'v0.46.2'
# CHECKSUMS: dict[pulsar.PLATFORM_TYPE, str] = {
#     'win-x86_64': '',
#     'linux-x86_64': '',
#     'linux-arm_64': '',
# }
ZELLIJ_CACHE = pulsar.CACHE_DIR / 'zellij/'

spell_book = SpellBook('zellij')

@spell_book.installer.bind
def install():

    file_name = {
        'win-x86_64': 'zellij-x86_64-pc-windows-msvc.zip',
        'linux-x86_64': 'zellij-x86_64-unknown-linux-gnu.tar.gz',
        'linux-arm_64': 'zellij-aarch64-unknown-linux-gnu.tar.gz',
    }[pulsar.PLATFORM]

    url = f'https://github.com/zellij-org/zellij/releases/download/{VERSION}/{file_name}'

    archive_path = ZELLIJ_CACHE / file_name

    summoning_circle.Download(
        url, archive_path,
    ).submit().result()

    exe_file_name = 'zellij.exe' if pulsar.PLATFORM == 'win-x86_64' else 'zellij'

    summoning_circle.Extraction(
        archive_path,
        exe_file_name,
        pulsar.BIN_DIR / exe_file_name,
    ).submit().result()

@spell_book.is_installed.bind
def is_installed():
    exe_file_name = 'zellij.exe' if pulsar.PLATFORM == 'win-x86_64' else 'zellij'
    return (pulsar.BIN_DIR / exe_file_name).exists()