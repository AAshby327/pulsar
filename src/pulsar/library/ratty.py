import time

from pulsar import env
from pulsar.library import SpellBook
from pulsar.summoning_circle import Installer, SummonerGoblin
from pulsar.downloader import Downloader
from pulsar.extractor import Extractor

VERSION_STR = 'v0.6.0'
DOWNLOAD_FILE: dict[env.PLATFORM_TYPE, str] = {
    'linux-x86_64': 'ratty-x86_64-unknown-linux-gnu.tar.xz',
    'linux-arm_64': 'ratty-aarch64-unknown-linux-gnu.tar.xz',
    'win-x86_64': 'ratty-x86_64-pc-windows-msvc.zip',
}

RATTY_CACHE = env.CACHE_DIR / 'ratty'

spellbook = SpellBook(
    name=__name__,
    invoke_without_command=True,
)

spellbook.installer = Installer(__name__)

@spellbook.installer.summon_ritual.bind
def download_files(goblin: SummonerGoblin):

    file = DOWNLOAD_FILE[env.PLATFORM]
    url = f'https://github.com/orhun/ratty/releases/download/{VERSION_STR}/{file}'

    downloader = Downloader(
        url=url,
        file_path=RATTY_CACHE/file,
    )

    downloader.start()
    while not downloader.is_finished():
        size = downloader.get_file_size()
        if size > 0:
            prog = downloader.get_progress() / size
        else: prog = None
        goblin.report_progress(
            prog
        )
        goblin.report_status(f"{downloader.get_speed()/1000} kB/s")
        time.sleep(0.1)

    downloader.shutdown()


@spellbook.installer.install_ritual.bind
def extract_exe(goblin: SummonerGoblin):

    extractor = Extractor(
        archive_path=RATTY_CACHE/DOWNLOAD_FILE[env.PLATFORM],
        extract_path=env.BIN_DIR/'ratty',
    )

    extractor.start()
    while not extractor.is_finished():
        size = extractor.get_file_size()
        if size > 0:
            prog = extractor.get_progress() / size
        else:
            prog = None

        goblin.report_progress(prog)
        goblin.report_status(f"{extractor.get_speed()/1000} kB/s")
        time.sleep(0.1)

    extractor.shutdown()

@spellbook.app.command()
def version():
    return "Ratty version 123"

