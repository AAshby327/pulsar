import typing
import time
import pathlib
import hashlib
import threading
import multiprocessing
from concurrent import futures
import contextvars
import tarfile
import zipfile

import requests

from pulsar.cli import stderr_console
from pulsar.spell_book_class import SpellBook


DOWNLOAD_CHUNK_SIZE = 64 * 1024
EXTRACTION_CHUNCK_SIZE = 64 * 1024
UPDATE_INTERVAL_SEC = 0.2
PROGRESS_BAR_WIDTH = 20


as_completed = futures.as_completed


_to_be_installed = set[SpellBook]()
_current_spell_book = contextvars.ContextVar[SpellBook]('_current_spell_book')

_install_pool: futures.ThreadPoolExecutor = None
_install_futures = dict[futures.Future, SpellBook]()

_thread_pool: futures.ThreadPoolExecutor = None
_thread_futures = set[futures.Future]()

_process_pool: futures.ProcessPoolExecutor = None
_process_futures = set[futures.Future]()

_update_queue: multiprocessing.Queue = None
_spell_book_tasks = dict[SpellBook, list[str]]()
_task_progress = dict[str]()
_task_status = dict[str, str]()


def install(
        spell_books: typing.Iterable[SpellBook],
        exclude: typing.Iterable[SpellBook] | None = None,
        reinstall: bool = False,
        refresh_cache: bool = False,
        workers: int = multiprocessing.cpu_count(),
        connections: int = 64,
        quiet: bool = False,
):

    # TODO add proper cancel proc
    
    global _to_be_installed
    global _install_pool
    global _install_futures
    global _thread_pool
    global _thread_futures
    global _process_pool
    global _process_futures
    global _update_queue
    
    _to_be_installed = set(spell_books)

    for sb in spell_books:
        _to_be_installed.update(sb.dependencies)

    # for sb in list(_to_be_installed):
    #     if sb.is_installed() \
    #     or not sb.installer.is_bound():
    #         _to_be_installed.remove(sb)

    try:

        if not quiet:
            live_loop_thread = threading.Thread(
                target=_rich_live_loop,
            )
            live_loop_thread.start()

        _install_pool = futures.ThreadPoolExecutor()
        _thread_pool = futures.ThreadPoolExecutor(max_workers=connections)
        _process_pool = futures.ProcessPoolExecutor(max_workers=workers)

        _install_futures = {
            _install_pool.submit(_install_task, sb): sb
            for sb in _to_be_installed
        }

        for future in futures.as_completed(_install_futures):
            _to_be_installed.remove(_install_futures[future])

        for future in futures.as_completed(_thread_futures):
            _thread_futures.remove(future)

        for future in futures.as_completed(_process_futures):
            _process_futures.remove(future)

    except:
        stderr_console.print_exception()

    finally:
        _install_pool.shutdown()
        _thread_pool.shutdown()
        _process_pool.shutdown()

        _install_futures.clear()
        _thread_futures.clear()
        _process_futures.clear()

        if not quiet:
            live_loop_thread.join()


def download_file(
        url: str,
        dest_path: pathlib.Path,
        checksum: str | None = None,
) -> futures.Future:
    global _thread_pool
    global _thread_futures
    global _current_spell_book

    # if dest_path.exists():
    #     f = futures.Future()
    #     f.set_result(None)
    #     return f

    task_id = f"Downloading {dest_path.name}"

    _add_task(
        task_id,
        _current_spell_book.get(),
        'blue',
    )

    f = _thread_pool.submit(
        _download_task,
        url=url,
        dest_path=dest_path,
        checksum=checksum,
        task_id=task_id,
    )

    _thread_futures.add(f)
    return f


def extract_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
) -> futures.Future:
    global _process_pool, _process_futures

    task_id = f"Extracting {file_name}"

    _add_task(
        task_id,
        _current_spell_book.get(),
        'yellow',
    )

    f = _process_pool.submit(
        _extract_task,
        archive=archive,
        file_name=file_name,
        dest_path=dest_path,
        task_id=task_id,
    )

    _process_futures.add(f)
    return f


def git_clone(
        url: str,
        dest_path: pathlib.Path,
):
    pass


def cancel():
    pass


def _rich_live_loop():

    from rich.live import Live
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.progress_bar import ProgressBar
    from rich.spinner import Spinner

    global _to_be_installed
    global _update_queue
    global _spell_book_tasks
    global _task_progress
    global _task_status

    _update_queue = multiprocessing.Queue()

    display = Live(
        "",
        console=stderr_console,
        refresh_per_second=1 / UPDATE_INTERVAL_SEC,
    )
    display.start()

    while len(_to_be_installed) > 0:
        while not _update_queue.empty():
            task_id, progress, status = _update_queue.get_nowait()
    
            if not isinstance(_task_progress[task_id], ProgressBar):
                assert isinstance(_task_progress[task_id], Spinner)
                _task_progress[task_id] = ProgressBar(
                    total=1.0,
                    width=PROGRESS_BAR_WIDTH,
                    complete_style=_task_progress[task_id].style,
                )
    
            if progress is None:
                _task_progress[task_id].pulse = True
            else:
                _task_progress[task_id].pulse = False
                _task_progress[task_id].update(progress)
    
            if status is not None:
                _task_status[task_id] = status
    
        table = Table(
            "Title", "Progress", "Status",
            box=None,
            show_header=False,
        )
    
        for spell_book, ids in list(_spell_book_tasks.items()):
    
            table.add_row(spell_book.name, "", "")
    
            for task_id in list(ids):

                progress = _task_progress[task_id]
                if isinstance(progress, ProgressBar) \
                and progress.completed == progress.total:
                    _spell_book_tasks[spell_book].remove(task_id)
                    if len(_spell_book_tasks[spell_book]) == 0:
                        del _spell_book_tasks[spell_book]

                    del _task_progress[task_id]
                    del _task_status[task_id]
                    continue
    
                table.add_row(
                    task_id,
                    _task_progress[task_id],
                    _task_status[task_id],
                )

        display.update(
            table,
            refresh=True,
        )

        time.sleep(UPDATE_INTERVAL_SEC)

    display.stop()

    _spell_book_tasks.clear()
    _task_progress.clear()
    _task_status.clear()

    _update_queue.close()
    _update_queue.join_thread()


def _add_task(
        task_id: str,
        spell_book: SpellBook,
        style: str | None = None,
):
    from rich.spinner import Spinner
    
    global _spell_book_tasks
    global _task_progress
    global _task_status

    if spell_book not in _spell_book_tasks:
        _spell_book_tasks[spell_book] = list()

    _spell_book_tasks[spell_book].append(task_id)

    _task_progress[task_id] = Spinner(
        'dots',
        style=style,
    )

    _task_status[task_id] = "Pending..."
    

def _update_task(
        task_id: str,
        progress: float | None,
        status: str | None = None,
):
    if _update_queue is None:
        return

    _update_queue.put_nowait((
        task_id, progress, status,
    ))


def _install_task(spell_book: SpellBook):
    global _current_spell_book

    _current_spell_book.set(spell_book)
    spell_book.installer()
    _current_spell_book.set(None)


def _download_task(
        url: str,
        dest_path: pathlib.Path,
        checksum: str | None,
        task_id: str,
):
    _update_task(
        task_id,
        0.0,
    )
    
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.with_suffix(dest_path.suffix + '.part')

    sha256 = hashlib.sha256()
    downloaded = 0

    try: 
        with requests.get(url, stream=True, timeout=(10, 60)) as response:
            response.raise_for_status()

            total = int(response.headers.get('Content-Length', 0))
            start = time.monotonic()
            last_update = start

            with temp_path.open('wb') as f:
                for chunk in response.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                    if not chunk: continue

                    f.write(chunk)
                    sha256.update(chunk)
                    downloaded += len(chunk)

                    now = time.monotonic()

                    if now - last_update < UPDATE_INTERVAL_SEC:
                        continue

                    speed = downloaded / (now - start)
                    speed_mbps = speed / (1024 * 1024)

                    _update_task(
                        task_id,
                        downloaded / total,
                        f"{speed_mbps} MiB/s",
                    )

                    last_update = now

        if checksum is not None \
        and sha256.hexdigest().lower() != checksum.lower():
            raise ValueError(f"SHA-256 checksum mismatch for {url}")

        temp_path.replace(dest_path)

        _update_task(
            task_id,
            1.0,
            "Download complete",
        )

    except:
        temp_path.unlink(missing_ok=True)
        raise


def _extract_task(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
        task_id: str,
):
    if zipfile.is_zipfile(archive):
        return _extract_zip_file(
            archive=archive,
            file_name=file_name,
            dest_path=dest_path,
            task_id=task_id,
        )

    if tarfile.is_tarfile(archive):
        return _extract_tar_file(
            archive=archive,
            file_name=file_name,
            dest_path=dest_path,
            task_id=task_id,
        )

    raise ValueError(f"Unsupported archive type: {archive}")


def _extract_zip_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
        task_id: str,
):

    _update_task(
        task_id=task_id,
        progress=0.0,
    )
    
    with zipfile.ZipFile(archive, 'r') as zf:
        total_size = zf.getinfo(file_name).file_size
        extracted = 0

        with zf.open(file_name) as source, dest_path.open('wb') as target:
            while chunk := source.read(EXTRACTION_CHUNCK_SIZE):
                target.write(chunk)
                extracted += len(chunk)

            _update_task(
                task_id=task_id,
                progress=extracted / total_size,
            )

    _update_task(
        task_id=task_id,
        progress=1.0,
        status="Extraction complete",
    )


def _extract_tar_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
        task_id: str,
):
    with tarfile.open(archive, 'r:*') as tf: # Just us r:gz for tar.gz files
        member = tf.getmember(file_name)

        if not member.isfile():
            raise ValueError(f"{file_name} is not a file in {archive}")

        total_size = member.size
        extracted = 0

        with tf.extractfile(member) as source, open(dest_path, 'wb') as target:
            while chunk := source.read(EXTRACTION_CHUNCK_SIZE):
                target.write(chunk)
                extracted += len(chunk)

                percent = (extracted / total_size) * 100 if total_size else 100.0
                # print(f"\rExtracting: {percent:.1f}% ({extracted}/{total_size} bytes)", end="", flush=True)

