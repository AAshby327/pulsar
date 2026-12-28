import typing
import time
import pathlib
import hashlib
import tarfile
import zipfile
import multiprocessing
from concurrent.futures import (
    ThreadPoolExecutor,
    ProcessPoolExecutor,
    as_completed,
    Future
)

import requests

from pulsar.spell_book_class import SpellBook


DOWNLOAD_CHUNK_SIZE = 256 * 1024 # 256 KiB
EXTRACTION_CHUNCK_SIZE = 256 * 1024 # 256 KiB

UPDATE_INTERVAL_SEC = 0.2


to_be_installed = set[SpellBook]()

install_pool: ThreadPoolExecutor = None
install_futures = dict[Future, SpellBook]()

download_pool: ThreadPoolExecutor = None
download_futures = set[Future]()

extraction_pool: ProcessPoolExecutor = None
extraction_futures = set[Future]()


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
    
    global to_be_installed
    global install_pool
    global install_futures
    global download_pool
    global download_futures
    global extraction_pool
    global extraction_futures
    
    to_be_installed = set(spell_books)

    for sb in spell_books:
        to_be_installed.update(sb.dependencies)

    for sb in list(to_be_installed):
        if sb.is_installed() \
        or not sb.installer.is_bound():
            to_be_installed.remove(sb)

    install_pool = ThreadPoolExecutor()
    download_pool = ThreadPoolExecutor(max_workers=connections)
    extraction_pool = ProcessPoolExecutor(max_workers=workers)

    install_futures = {
        install_pool.submit(sb.installer): sb
        for sb in to_be_installed
    }

    for future in as_completed(install_futures):
        to_be_installed.remove(install_futures[future])

    for future in as_completed(download_futures):
        download_futures.remove(future)

    for future in as_completed(extraction_futures):
        extraction_futures.remove(future)

    install_pool.shutdown()
    download_pool.shutdown()
    extraction_pool.shutdown()

    install_futures.clear()
    download_futures.clear()
    extraction_futures.clear()


def download_file(
        url: str,
        dest_path: pathlib.Path,
        checksum: str | None = None,
) -> Future:
    global download_pool, download_futures

    f = download_pool.submit(
        _download_task,
        url=url,
        dest_path=dest_path,
        checksum=checksum,
    )

    download_futures.add(f)
    return f


def extract_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
) -> Future:
    global extraction_pool, extraction_futures

    f = extraction_pool.submit(
        _extract_task,
        archive=archive,
        file_name=file_name,
        dest_path=dest_path,
    )

    extraction_futures.add(f)
    return f


def git_clone(
        url: str,
        dest_path: pathlib.Path,
):
    pass


def cancel():
    pass


def _download_task(
        url: str,
        dest_path: pathlib.Path,
        checksum: str | None,
):
    if dest_path.exists():
        return
    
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

            print("TOTAL: ", total)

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

                    progress = downloaded / total * 100

                    print(
                        f"\rDownloaded: {progress:.1f}% "
                        f"| {speed_mbps} MiB/s",
                        end='',
                        flush=True,
                    )

                    last_update = now

        if checksum is not None \
        and sha256.hexdigest().lower() != checksum.lower():
            raise ValueError(f"SHA-256 checksum mismatch for {url}")

        temp_path.replace(dest_path)

    except:
        temp_path.unlink(missing_ok=True)
        raise


def _extract_task(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
):
    if zipfile.is_zipfile(archive):
        return _extract_zip_file(
            archive=archive,
            file_name=file_name,
            dest_path=dest_path,
        )

    if tarfile.is_tarfile(archive):
        return _extract_tar_file(
            archive=archive,
            file_name=file_name,
            dest_path=dest_path,
        )

    raise ValueError(f"Unsupported archive type: {archive}")


def _extract_zip_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
):
    with zipfile.ZipFile(archive, 'r') as zf:
        total_size = zf.getinfo(file_name).file_size
        extracted = 0

        with zf.open(file_name) as source, dest_path.open('wb') as target:
            while chunk := source.read(EXTRACTION_CHUNCK_SIZE):
                target.write(chunk)
                extracted += len(chunk)

            percent = (extracted / total_size) * 100
            print(f"\rExtracting: {percent:.1f}% ({extracted}/{total_size} bytes)", end="", flush=True)


def _extract_tar_file(
        archive: pathlib.Path,
        file_name: str,
        dest_path: pathlib.Path,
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
                print(f"\rExtracting: {percent:.1f}% ({extracted}/{total_size} bytes)", end="", flush=True)

