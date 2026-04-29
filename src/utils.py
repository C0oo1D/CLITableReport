from abc import abstractmethod
from collections import defaultdict
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from csv import DictReader, Sniffer, Dialect
from functools import partial
from logging import getLevelName, ERROR, WARNING, INFO, DEBUG
from pathlib import Path
from typing import Literal

from tabulate import tabulate


MESSAGE_LEVELS = ['error', 'warning', 'info', 'debug']
type Typecast = dict[type, int | Iterable[int]]  # dict[type to typecast, result column index(es)]


def format_path(path: Path) -> str:
    """Format path in correct way (repr - not path, str - has no double quotes)"""
    return f'"{path}"'

def get_app_path() -> Path:
    """Get relative to current working directory app path (absolute - if not possible)"""
    if str(cwd := Path.cwd()) in str(path := Path(__file__)):
        parts = []
        while (path := path.parent) != cwd:
            parts.append(path.name)
        return Path().joinpath(*parts[::-1])
    return path.parent


class CLIError(ValueError):
    """Base class for any error with logging to CLI (by default traceback is skipped)"""
    def __init__(self, message: str, *args, **kwargs):
        items = ()
        if args and isinstance(args[0], Iterable):
            items, *args = args
        logger.error(message, items)
        super().__init__(message, *args, **kwargs)


class _Logger:
    """Logger interface imitation for CLI"""
    _level: int
    _target: Callable = print
    _log_placeholder = "  {:7} || ".format

    nl = '\n' + _log_placeholder('')    # New Line

    def __init__(self, level: int = WARNING):
        super().__init__()
        self._level = level

        self.error = partial(self.write, ERROR)
        self.warning = partial(self.write, WARNING)
        self.info = partial(self.write, INFO)
        self.debug = partial(self.write, DEBUG)

    def set_level(self, level_str: Literal[*MESSAGE_LEVELS]):
        self._level = getLevelName(level_str.upper())

    def write(self, level: int, message: str, items: Iterable = ()):
        if level >= self._level:
            if items:
                items = [(format_path if isinstance(item, Path) else str)(item) for item in items]
                message += f": {', '.join(items)}"
            print(self._log_placeholder(getLevelName(level)) + message)


logger = _Logger()


class ReportBase:
    """Base class for any report module implementation"""
    _get_dialect: Callable[[str], Dialect] = Sniffer().sniff

    def __str__(self):
        return type(self).__name__

    @contextmanager
    def parse_csv(self, file_path: Path):
        """File operations for parsing csv"""
        with file_path.open(encoding='utf-8') as file:
            dialect = self._get_dialect(file.read(1024))
            file.seek(0)
            yield DictReader(file, dialect=dialect)

    @staticmethod
    def filter_cols_handler(filter_cols: Iterable[str], headers: Iterable[str]
                            ) -> Callable[[list], list]:
        """Prepare filtering columns handler"""
        cols_map = {x: i for i, x in enumerate(headers)}
        cols = tuple((cols_map[x] for x in filter_cols))

        def handler(row):
            return [row[i] for i in cols]

        return handler

    @staticmethod
    def typecast_cols_handler[T: list](typecast_cols: Typecast) -> Callable[[T], T]:
        """Prepare typecast columns handler"""
        types = tuple({col: col_type
                       for col_type, cols in typecast_cols.items()
                       for col in ((cols,) if isinstance(cols, int) else cols)
                       }.items())

        def handler(row):
            try:
                for col, col_type in types:
                    row[col] = col_type(row[col])
            except Exception as exc:
                raise CLIError(f"Typecasting columns failed: {exc}")
            return row

        return handler

    def get_data[T: Iterable](self, file_paths: Iterable[Path], *,
                              filter_cols: Iterable[str] = (),
                              typecast_cols: Typecast = None,
                              filter_rows: Callable[[T], T | None] | None = None,
                              sort_col: int | None = None):
        """Handle files for report with optional filtering, typecasting and sorting filtered"""

        # Load all tables and filter cols if provided
        tables = defaultdict(list)
        for file_path in file_paths:
            with self.parse_csv(file_path) as data:
                headers = data.fieldnames

                # Prepare handlers
                handlers = []
                if filter_cols:
                    handlers.append(self.filter_cols_handler(filter_cols, headers))
                if typecast_cols:
                    handlers.append(self.typecast_cols_handler(typecast_cols))
                if filter_rows:
                    handlers.append(filter_rows)

                # Parse and filter data
                result = []
                for row in data.reader:
                    for handler in handlers:
                        row = handler(row)
                    if row:
                        result.append(row)

                # Add table by its columns (provided or all available from file)
                tables[tuple(filter_cols or headers)].extend(result)

        # Check that tables in one-style (same columns and its order)
        if len(tables) != 1:
            raise NotImplementedError("Merging tables with different headers is not implemented")
        headers, data = tables.popitem()

        # Sort table in-place if column provided
        if sort_col is not None:
            data.sort(key=lambda x: float(x[sort_col]), reverse=True)

        return data

    @staticmethod
    def format(data, headers):
        """One-style table format"""
        return tabulate(data, headers=headers, tablefmt="grid")

    @abstractmethod
    def __call__(self, file_paths: Iterable[Path]) -> str:
        """Main entry point to report handling"""
