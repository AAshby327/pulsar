from pulsar import env
from pulsar import summoning_circle
from pulsar.spell_book_class import SpellBook

VERSION = 'v0.6.0'
CHECKSUMS: dict[env.PLATFORM_TYPE, str] = {
    'win-x86_64': 'd881d8dcbf8a758ba85f38bc600c7b3911d491e69d4b3e49843ed1536aeb45ed',
    'linux-x86_64': '28fd58ff7f98f7509d77307ed12633d748feca8fe14dca15a3644eb9f23eeacd',
    'linux-arm_64': '5a0b09466ed444f32328cc4478b7078c31283878e958193c5a5aafdb1d6e0ef1',
}
RATTY_CACHE = env.CACHE_DIR / 'ratty/'

from pulsar.library import xonsh

spell_book = SpellBook('ratty', set([xonsh.spell_book]))

@spell_book.installer.bind
def install():

    file_name = {
        'win-x86_64': 'ratty-x86_64-pc-windows-msvc.zip',
        'linux-x86_64': 'ratty-x86_64-unknown-linux-gnu.tar.xz',
        'linux-arm_64': 'ratty-aarch64-unknown-linux-gnu.tar.xz',
    }[env.PLATFORM]

    url = f'https://github.com/orhun/ratty/releases/download/{VERSION}/{file_name}'

    archive_path = RATTY_CACHE / file_name

    summoning_circle.download_file(
        url, archive_path, CHECKSUMS[env.PLATFORM],
    ).result()

    exe_file_name = 'ratty.exe' if env.PLATFORM == 'win-x86_64' else 'ratty'

    summoning_circle.extract_file(
        archive_path, 
        exe_file_name,
        env.BIN_DIR / exe_file_name,
    ).result()

@spell_book.is_installed.bind
def is_installed():
    exe_file_name = 'ratty.exe' if env.PLATFORM == 'win-x86_64' else 'ratty'
    return (env.BIN_DIR / exe_file_name).exists()