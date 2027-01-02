# TODO:
# uv group sync phase
# post install function phase
# checksum handling (Save checksum to lock file on first download like uv.lock)
# Make ritual bars disappear when finished


import typing
import abc
import time
import multiprocessing
from concurrent import futures
import contextvars
import pathlib

import zipfile
import tarfile

from pulsar.cli import stderr_console
from pulsar.spell_book_class import SpellBook

if typing.TYPE_CHECKING:
    import multiprocessing.synchronize

DOWNLOAD_CHUNK_SIZE = 64 * 1024
EXTRACTION_CHUNCK_SIZE = 64 * 1024
UPDATE_INTERVAL_SEC = 0.2
PROGRESS_BAR_WIDTH = 20

as_completed = futures.as_completed


_installing = set[SpellBook]()
_install_futures = dict[futures.Future, SpellBook]()

_thread_pool: futures.ThreadPoolExecutor = None
_process_pool: futures.ProcessPoolExecutor = None

_next_ritual_id = 0
_rituals = dict[int, 'Ritual']()
_ritual_data = dict['Ritual', 'Ritual._Data']()
_ritual_futures = dict['Ritual', futures.Future]()
_current_spell_book = contextvars.ContextVar[SpellBook]('_current_spell_book')

_update_queue: multiprocessing.Queue['Ritual._Data'] = None
_cancel_event = multiprocessing.Event()


class Ritual(abc.ABC):

    name: str
    spell_book: str
    style: str
    multiprocessed: bool
    
    submit_time: float | None


    class _Data(typing.TypedDict):
        ritual_id: int
        progress: typing.NotRequired[float | None]
        status: typing.NotRequired[str]


    class Canceled(Exception):
        pass


    def __init__(
            self,
            name: str,
            style: str,
            multiprocessed: bool = False,
    ):
        global _next_ritual_id
        global _current_spell_book
        
        self.id = _next_ritual_id
        _next_ritual_id += 1

        self.name = name
        self.spell_book = _current_spell_book.get().name
        self.style = style
        self.multiprocessed = multiprocessed

        self.submit_time = None


    def __hash__(self):
        return self.id


    def submit(self):    
        global _thread_pool
        global _process_pool
    
        global _rituals
        global _ritual_data
        global _ritual_futures
        

        if self in _ritual_futures:
            raise RuntimeError(f"Ritual '{self.name}' has already been started")

        self.submit_time = time.monotonic()

        _rituals[self.id] = self
        _ritual_data[self] = Ritual._Data(
            ritual_id=self.id,
            progress=None,
            status="Pending...",
        )

        if self.multiprocessed:
            assert _process_pool is not None
            future = _process_pool.submit(self)

        else:
            assert _thread_pool is not None
            future = _thread_pool.submit(self)

        _ritual_futures[self] = future
        return future


    def is_canceled(self) -> bool: 
        global _cancel_event
        return _cancel_event.is_set()


    def future(self) -> futures.Future:
        global _ritual_futures
        return _ritual_futures[self]


    def wait(self, timeout: float | None):
        self.future().result(timeout)


    def update_progress(self, progress: float | None):
        global _update_queue
        _update_queue.put_nowait(
            Ritual._Data(
                ritual_id=self.id,
                progress=progress,
            )
        )


    def update_status(self, status: str):
        global _update_queue
        _update_queue.put_nowait(
            Ritual._Data(
                ritual_id=self.id,
                status=status,
            )
        )


    def __call__(self):

        # Send start message

        self.__run__()

        self.update_progress(1.0)
        self.update_status("Completed")


    @abc.abstractmethod
    def __run__(self): ...


def install(
        spell_books: typing.Iterable[SpellBook],
        exclude: typing.Iterable[SpellBook] | None = None,
        reinstall: bool = False,
        refresh_cache: bool = False,
        max_processes: int = multiprocessing.cpu_count(),
        max_threads: int = 64,
        quiet: bool = False,
):
    global _installing
    global _install_futures

    global _thread_pool
    global _process_pool

    global _update_queue
    global _rituals
    global _ritual_data
    global _ritual_futures
    
    global _cancel_event

    if reinstall:
        uninstall(spell_books)

    _installing = set(spell_books)

    # Include dependencies
    for sb in list(_installing):
        _installing.update(sb.dependencies)

    excluded = set(exclude) if exclude is not None else set()

    # Remove already installed and excluded
    # for sb in list(_installing):
    #     if sb in excluded \
    #     or sb.is_installed() \
    #     or not sb.installer.is_bound():
    #         _installing.remove(sb)

    orb = _PonderingOrb() if not quiet else None
    traceback = None

    try:
        _update_queue = multiprocessing.Queue()
        _cancel_event.clear()

        install_pool = futures.ThreadPoolExecutor()
        _thread_pool = futures.ThreadPoolExecutor(max_workers=max_threads)
        _process_pool = futures.ProcessPoolExecutor(
            max_workers=max_processes,
            initializer=_init_proc,
            initargs=(_update_queue, _cancel_event),
        )

        _install_futures = {
            install_pool.submit(_install_spell_book, sb): sb
            for sb in _installing
        }

        while len(_install_futures) > 0 \
        and not _cancel_event.is_set():

            for future in list(_install_futures):
                if future.running():
                    continue

                # Raise Exception if failed
                future.result()

                del _install_futures[future]

            # Process ritual updates
            while not _update_queue.empty():
                update = _update_queue.get_nowait()
                ritual = _rituals[update['ritual_id']]
                _ritual_data[ritual].update(update)

            if orb is not None:
                orb.update()

            time.sleep(UPDATE_INTERVAL_SEC)
            
    except KeyboardInterrupt:
        pass

    except Exception:
        from rich.traceback import Traceback
        traceback = Traceback()

    finally:
        _cancel_event.set()

        if orb is not None:
            orb.stop()

        if traceback is not None:
            stderr_console.print(traceback)

        t_pool = _thread_pool
        p_pool = _process_pool

        _thread_pool = None
        _process_pool = None

        install_pool.shutdown(cancel_futures=True)
        t_pool.shutdown(cancel_futures=True)
        p_pool.shutdown(cancel_futures=True)

        _update_queue.close()
        _update_queue.join_thread()
        _update_queue = None

        _installing = set()
        _install_futures.clear()

        _rituals.clear()
        _ritual_data.clear()
        _ritual_futures.clear()

        # Call uninstall for books that finished if error


def wait_for_install(
        spell_book: SpellBook | str,
):
    global _installing
    global _install_futures

    from pulsar import library

    if isinstance(spell_book, str):
        spell_book = library.get(spell_book)

    if spell_book.is_installed():
        return

    if spell_book not in _installing:
        raise ValueError(f"{spell_book.name} is not being installed")

    for future, book in _install_futures.items():
        if book is spell_book:
            future.result()
            return

    raise RuntimeError(f"What.")


def uninstall(
        spell_books: typing.Iterable[SpellBook],
):
    for sb in spell_books:
        if not sb.is_installed() \
        or not sb.uninstaller.is_bound():
            continue

        sb.uninstaller()


def _init_proc(
        queue: multiprocessing.Queue,
        cancel_event: multiprocessing.synchronize.Event,
):
    global _update_queue
    global _cancel_event

    _update_queue = queue
    _cancel_event = cancel_event


def _install_spell_book(spell_book: SpellBook):
    global _current_spell_book

    _current_spell_book.set(spell_book)

    spell_book.installer()

    _current_spell_book.set(None)


class _PonderingOrb:
    def __init__(self):

        from rich.live import Live
        from rich.progress_bar import ProgressBar

        self.live = Live(
            console=stderr_console,
            refresh_per_second=1/UPDATE_INTERVAL_SEC,
        )
        self.live.start()

        self.ritual_progress_bars = dict[Ritual, ProgressBar]()


    def update(self):
        global _installing
        global _ritual_data

        from rich.panel import Panel
        from rich.table import Table
        from rich.progress_bar import ProgressBar

        book_list = Table("spell_books", box=None, show_header=False, expand=True)

        for sb in _installing:

            rituals = sorted(
                [r for r in _ritual_data if r.spell_book == sb.name],
                key=(lambda r: r.submit_time),
            )

            if len(rituals) == 0:
                continue

            progress_table = Table(
                box=None, 
                show_header=False,
            )
            progress_table.add_column(width=15, no_wrap=True, overflow='ellipsis')
            progress_table.add_column(width=PROGRESS_BAR_WIDTH)
            progress_table.add_column()

            book_list.add_row(Panel(
                progress_table,
                title=sb.name,
                title_align='left',
                expand=True,
            ))

            for ritual in rituals:

                if ritual not in self.ritual_progress_bars:
                    self.ritual_progress_bars[ritual] = ProgressBar(
                        total = 1.0,
                        width=PROGRESS_BAR_WIDTH,
                        complete_style=ritual.style,
                    )

                data = _ritual_data[ritual]
                bar = self.ritual_progress_bars[ritual]

                if data['progress'] is None:
                    bar.pulse = True
                else:
                    bar.pulse = False
                    bar.completed = data['progress']

                progress_table.add_row(
                    ritual.name,
                    bar,
                    data['status']
                )

        self.live.update(book_list)
    

    def stop(self):
        self.live.stop()


class Download(Ritual):
    def __init__(
            self,
            url: str,
            dest_path: pathlib.Path,
    ):
        super().__init__(
            name=f"Downloading {url}",
            style='blue',
            multiprocessed=False,
        )

        self.url = url
        self.dest_path = dest_path

    def __run__(self):

        import requests

        self.update_progress(0.0)

        self.dest_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.dest_path.with_suffix(self.dest_path.suffix + '.part')

        downloaded = 0

        try:
            with requests.get(self.url, stream=True, timeout=(10, 60)) as response:
                response.raise_for_status()

                total = int(response.headers.get('Content-Length', 0))
                last_update = time.monotonic()

                if total == 0:
                    self.update_progress(None)

                with temp_path.open('wb') as file:
                    for chunk in response.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                        
                        if self.is_canceled():
                            raise Ritual.Canceled()
                        
                        if not chunk: continue

                        file.write(chunk)
                        downloaded += len(chunk)

                        now = time.monotonic()

                        if now - last_update < UPDATE_INTERVAL_SEC:
                            continue

                        if total > 0:
                            self.update_progress(downloaded/total)

                        speed_bps = downloaded / (now - last_update)

                        units = ["B/s", "KiB/s", "MiB/s", "GiB/s", "TiB/s"]

                        for unit in reversed(units):
                            if abs(speed_bps) < 1024:
                                self.update_status(f"{speed_bps:.2f} {unit}")
                                break
                            speed_bps /= 1024
                        else:
                            self.update_status(f"{speed_bps:.2f} {units[-1]}")

                        last_update = now

            temp_path.replace(self.dest_path)

        except:
            temp_path.unlink(missing_ok=True)
            raise


class Extraction(Ritual):
    def __init__(
            self,
            archive: pathlib.Path,
            file_name: str,
            dest_path: pathlib.Path,
    ):
        super().__init__(
            name=f"Extracting {file_name}",
            style='yellow',
            multiprocessed=True,
        )

        self.archive = archive
        self.file_name = file_name
        self.dest_path = dest_path


    def __run__(self):
        self.update_progress(0.0)

        self.dest_path.parent.mkdir(parents=True, exist_ok=True)

        if zipfile.is_zipfile(self.archive):
            return self._extract_zip()

        if tarfile.is_tarfile(self.archive):
            return self._extract_tar()

        raise ValueError(f"Unsupported archive type: {self.archive}")


    def _extract_zip(self):
        with zipfile.ZipFile(self.archive, 'r') as zf:
            total_size = zf.getinfo(self.file_name).file_size
            extracted = 0

            last_update = time.monotonic()

            with zf.open(self.file_name) as source, \
            self.dest_path.open('wb') as target:

                while chunk := source.read(EXTRACTION_CHUNCK_SIZE):

                    if self.is_canceled():
                        raise Ritual.Canceled()

                    target.write(chunk)
                    extracted += len(chunk)

                    now = time.monotonic()

                    if now - last_update < UPDATE_INTERVAL_SEC:
                        continue

                    self.update_progress(extracted/total_size)

                    speed_bps = extracted / (now - last_update)

                    units = ["B/s", "KiB/s", "MiB/s", "GiB/s", "TiB/s"]

                    for unit in reversed(units):
                        if abs(speed_bps) < 1024:
                            self.update_status(f"{speed_bps:.2f} {unit}")
                            break
                        speed_bps /= 1024
                    else:
                        self.update_status(f"{speed_bps:.2f} {units[-1]}")

                    last_update = now


    def _extract_tar(self):
        with tarfile.open(self.archive, 'r:*') as tf:
            member = tf.getmember(self.file_name)

            if not member.isfile():
                raise ValueError(f"{self.file_name} is not a file in {self.archive}")

            total_size = member.size
            extracted = 0

            last_update = time.monotonic()

            with tf.extractfile(member) as source, \
            self.dest_path.open('wb') as target:
                while chunk := source.read(EXTRACTION_CHUNCK_SIZE):
                    
                    if self.is_canceled():
                        raise Ritual.Canceled()
                    
                    target.write(chunk)
                    extracted += len(chunk)

                    now = time.monotonic()
                    
                    if now - last_update < UPDATE_INTERVAL_SEC:
                        continue

                    self.update_progress(extracted/total_size)

                    speed_bps = extracted / (now - last_update)

                    units = ["B/s", "KiB/s", "MiB/s", "GiB/s", "TiB/s"]

                    for unit in reversed(units):
                        if abs(speed_bps) < 1024:
                            self.update_status(f"{speed_bps:.2f} {unit}")
                            break
                        speed_bps /= 1024
                    else:
                        self.update_status(f"{speed_bps:.2f} {units[-1]}")

                    last_update = now
