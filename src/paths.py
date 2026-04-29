from collections.abc import Callable
from functools import cache, partial
from pathlib import Path
from typing import overload

from utils import logger, CLIError


type Items = list[str | list[str]]
type Paths = tuple[Path, ...]


def is_proper_file(file: Path, ext: str) -> bool:
    return file.is_file() and file.name[0] not in '._' and file.suffix == ext


def get_path(item: str, ext: str, default_dir_getter: Callable[[], Path]) -> Path | None:
    """Getting path from str with possible file extension and check if it exists"""
    if '::' in item:
        raise NotImplementedError('Selecting specific report in report module is not implemented')

    checked = []
    make_path = (lambda x: Path(x)) if Path(item).is_absolute() else default_dir_getter().joinpath
    while not (path := make_path(item)).exists():
        checked.append(path)
        if item.endswith(ext):
            break
        item += ext
    else:
        logger.debug("Path found", [path])
        return path

    logger.info("Path not exists", checked)
    return None


@overload
def get_paths_groups(items: Items, ext: str, name: str, default_dir_getter: Callable[[], Path],
                     pairs: bool = False) -> tuple[Paths]: ...

@overload
def get_paths_groups(items: Items, ext: str, name: str, default_dir_getter: Callable[[], Path],
                     pairs: bool = True) -> tuple[Paths, ...]: ...

def get_paths_groups(items: Items, ext: str, name: str, default_dir_getter: Callable[[], Path],
                     pairs: bool = True) -> tuple[Paths, ...]:
    """Getting group paths on files from provided items (files/directories to files only)"""
    if not items:
        items = [default_dir_getter()]

    paths_groups = []
    for i, group_item in enumerate(items):
        if isinstance(group_item, str | Path):
            group_item = [group_item]

        paths = []
        for item in group_item:
            if isinstance(item, Path):
                path = item
                if not path.exists():
                    continue
            elif not (path := get_path(item, ext, default_dir_getter)):
                continue

            if path.is_dir():
                paths.extend(path for path in path.iterdir() if is_proper_file(path, ext))
            else:
                paths.append(path)

        if paths:
            paths_groups.append(paths := tuple(paths))
            logger.debug(f"Added found {name!r} path(s)", paths)
        elif pairs:
            raise CLIError(f"Pair {i} has no available {name!r} - {group_item} is not exists")
        else:
            logger.warning(f'Skipped not exists item(s): {group_item}')

    if not paths_groups:
        raise CLIError(f"Cannot get {name!r} paths from {items=}")
    return tuple(paths_groups)


@cache
def resolve_default_dir(name: str, ext: str, default_dir: Path, cli_default_dir: Path) -> Path:
    """Resolve default dir, check that proper files exists in it and cache result path"""
    if cli_default_dir:
        action_desc = f"{name!r} default directory path to {cli_default_dir}"
        if cli_default_dir.is_dir():
            default_dir = cli_default_dir
            logger.info(f"Changed {action_desc}")
        else:
            logger.warning(f"Ignored change {action_desc} - it is not a directory")
            if not default_dir.is_dir():
                raise CLIError(f'Default {name!r} directory ({default_dir}) is not exists')

    for path in default_dir.iterdir():
        if is_proper_file(path, ext):
            break
    else:
        raise CLIError(f"Default {name!r} directory has no any proper file")

    logger.debug(f'Default {name!r} directory exists and has proper files')
    return default_dir

@overload
def get_pairs(cli_files: Items, cli_files_dir: Path, files_dir: Path,
              cli_reports: Items, cli_reports_dir: Path, reports_dir: Path,
              pairs: bool = False) -> tuple[tuple[Paths, Paths]]: ...

@overload
def get_pairs(cli_files: Items, cli_files_dir: Path, files_dir: Path,
              cli_reports: Items, cli_reports_dir: Path, reports_dir: Path,
              pairs: bool = True) -> tuple[tuple[Paths, Paths], ...]: ...

def get_pairs(cli_files: Items, cli_files_dir: Path, files_dir: Path,
              cli_reports: Items, cli_reports_dir: Path, reports_dir: Path,
              pairs: bool = True) -> tuple[tuple[Paths, Paths], ...]:
    """Get files and reports paths groups as pairs with one or more pairs inside"""
    if pairs:
        if (lf := len(cli_files)) != (lr := len(cli_reports)):
            raise CLIError(f"Files ({lf}) and reports ({lr}) lengths differ - cannot be pairs")

    paths_groups = []
    for name, ext, default_dir, cli_default_dir, cli_items in (
        ("files", ".csv", files_dir, cli_files_dir, cli_files),
        ("reports", ".py", reports_dir, cli_reports_dir, cli_reports),
    ):
        default_dir_getter = partial(resolve_default_dir, name, ext, default_dir, cli_default_dir)
        paths_groups.append(get_paths_groups(cli_items, ext, name, default_dir_getter, pairs))

    return tuple(zip(*paths_groups, strict=True))
