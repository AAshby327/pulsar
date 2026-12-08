import typing
import abc
import pathlib
import contextvars
import threading
import multiprocessing.connection
import multiprocessing.context

if typing.TYPE_CHECKING:

    import multiprocessing.synchronize

    Event = typing.Union[
        threading.Event,
        multiprocessing.synchronize.Event
    ]


_calling_goblin: contextvars.ContextVar[typing.Optional['_Goblin']] \
        = contextvars.ContextVar('_calling_goblin', default=None)



class Spell[**P, R](abc.ABC):

    _lock: threading.Lock

    def __init__(self):
        self._lock = threading.Lock()

    @abc.abstractmethod
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R: ...

    def __cancel__(self):
        pass

    def __setattr__(self, name: str, value):

        if name.startswith('_') or not hasattr(self, '_lock'):
            object.__setattr__(self, name, self)
            return

        with self._lock:
            object.__setattr__(self, name, value)

        


class _Goblin:

    @property
    def on_completion(self) -> Event: ...

    def __init__(self): ...

    def assign(self, spell: 'Spell', *args, **kwargs): ...

    def result(self): ...

    def cancel(self): ...

    def reset(self): ...

    def _sync_attr(self, name: str, value): ...








# class _Goblin:

#     def __init__(self):
#         self._lock = threading.Lock()

#     def _sync_property(
#         self,
#         spell: Spell,
#         name: str,
#         value: typing.Any,
#     ):
#         pass





# class Spell[**P, R]:

#     _func: typing.Callable[typing.Concatenate[typing.Self, P], R]

#     _lock: threading.Lock
#     _stop_event: Event

#     def __init__(
#             self, 
#             func: typing.Callable[typing.Concatenate[typing.Self, P], R],
#     ):
#         self._func = func
#         self._lock = threading.Lock()

#     def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
#         result = self._func(self, *args, **kwargs)
#         return result

#     def __setattr__(self, name: str, value):
#         if name.startswith('_') \
#         or (gob := _job_assignments.get(self, None)) is None:
#             object.__setattr__(self, name, value)
#             return

#         with self._lock:
#             gob._sync_property(self, name, value)

        





# class ApprenticeGoblin:

#     name: str

#     _thread: threading.Thread | None
#     _lock: threading.Lock
#     _stop_event: threading.Event

#     _result: Exception | typing.Any

#     def __init__(self):
#         self.name = ''
#         self._thread = None
#         self._lock = threading.Lock()
#         self._stop_event = threading.Event()
#         self._result = None

#     def assign_task(
#         self, 
#         task: Spell,
#     ):
#         with self._lock:
#             assert self._thread is None

#             self._stop_event.clear()
#             self._result = None

#             self._thread = threading.Thread(
#                 target=task,
#                 daemon=True,
#             )

#             self._thread.start()

#     def is_finished(self) -> bool:
#         return self._stop_event.is_set()

#     def result(self, timeout: float | None = None) -> Exception | typing.Any:
#         self._stop_event.wait(timeout)
#         return self._result

#     def stop(self):
#         pass