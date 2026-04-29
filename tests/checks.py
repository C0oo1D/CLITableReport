from collections.abc import Callable, Sequence
from contextlib import nullcontext as passing, contextmanager
from re import escape

from pytest import raises


type CheckResult[T] = Callable[[T], bool]
type AdoptResult[Tin, Tout] = Callable[[Tin], Tout]


def endswith[T: str](text: T) -> CheckResult[T]:
    def wrapper(result: T):
        return result.endswith(text)
    return wrapper


def is_equal[T](obj: T) -> CheckResult[T]:
    def wrapper(result: T):
        return result == obj
    return wrapper


def is_instance[T: type](obj: T) -> CheckResult:
    def wrapper(result):
        return isinstance(result, obj)
    return wrapper


def get_item(i: int, next_result: CheckResult | AdoptResult) -> AdoptResult[Sequence, object]:
    def wrapper(result: Sequence):
        return next_result(result[i])
    return wrapper


@contextmanager
def check(result):
    raises_obj = None
    if isinstance(result, type) and issubclass(result, Exception):
        raises_obj = raises(result)
    elif isinstance(result, Exception):
        raises_obj = raises(type(result), match=escape(result.args[0]))

    with raises_obj or passing() as context:
        yield context