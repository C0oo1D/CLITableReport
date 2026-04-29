from argparse import ArgumentParser, Namespace
from importlib import import_module
from pathlib import Path

from paths import get_pairs
from utils import MESSAGE_LEVELS, get_app_path, CLIError, logger, ReportBase


def parse_cli(files_dir: Path, reports_dir: Path) -> Namespace:
    parser = ArgumentParser(description='Simple CLI Table Report printer')
    parser.add_argument('-f', '--files', action="append", nargs='+', default=[],
                        metavar='FILE/DIR',
                        help=f'CSV files/dirs (default: "{files_dir}")')
    parser.add_argument('-r', '--report', action="append", nargs='+', default=[],
                        metavar='NAME/FILE/DIR',
                        help=f'Report names/files/dirs (default: "{reports_dir}")')
    parser.add_argument('-fd', '--files-dir', type=Path,
                        help='Override files directory (for relative files/dirs)')
    parser.add_argument('-rd', '--reports-dir', type=Path,
                        help='Override reports directory (for relative files/dirs)')
    # parser.add_argument('-ndt', '--no_duplicate_titles', action='store_true',
    #                     help='Eliminates title duplicates (unsafe - the video ID may differ)')
    parser.add_argument('-sr', '--sub-reports', action='store_true',
                        help='Run all sub reports from module (default: last one)')
    parser.add_argument('-p', '--pairs', action='store_true',
                        help='Handle reports and files as pair groups (lengths must be equal)')
    parser.add_argument('-l', '--level', type=str.lower, choices=MESSAGE_LEVELS, default='warning',
                        help='Minimal displayed messages level (default: warning)')
    return parser.parse_args()


def get_reports(reports_path: Path, sub_reports: bool) -> tuple[ReportBase, ...]:
    reports, name = [], reports_path.stem
    module_name = '.'.join(reports_path.parts)[:-3]
    errors = []
    while module_name:
        try:
            module = import_module(module_name)
            break
        except Exception as exc:
            errors.append(msg := f'\t{module_name}: {exc}')
            logger.debug(msg)
            if '.' in module_name:
                _, module_name = module_name.split('.', maxsplit=1)
            else:
                module_name = ''
    else:
        raise CLIError(logger.nl.join((f"Cannot import {name!r} report module:", *errors)))

    if sub := [v for k, v in module.__dict__.items()
               if not k.startswith('_')
                  and isinstance(v, type)
                  and issubclass(v, ReportBase)
                  and v != ReportBase
               ]:
        if not sub_reports:
            sub = (sub[-1],)
        reports.extend(report() for report in sub)
    else:
        raise CLIError(f"Cannot find any public implementation in {name!r} report module")

    logger.debug(f'Found report(s) at "{reports_path}"', reports)
    return tuple(reports)


def main():
    app_dir = get_app_path()
    files_dir = app_dir / 'files'
    reports_dir = app_dir / 'reports'

    cli = parse_cli(files_dir, reports_dir)

    logger.set_level(cli.level)
    logger.info(logger.nl.join((
        f'Working directory: "{Path.cwd()}"',
        f'App directory: "{app_dir}"',
        f'Files (data) directory: "{files_dir}"',
        f'Reports (handlers) directory: "{reports_dir}"'
    )))
    for files_paths, reports_paths in get_pairs(cli.files, cli.files_dir, files_dir,
                                                cli.report, cli.reports_dir, reports_dir,
                                                cli.pairs):
        for reports_path in reports_paths:
            for report in get_reports(reports_path, cli.sub_reports):
                logger.info(f"Run {report} report with files", files_paths)
                doc = f' ({doc.split('\n', maxsplit=1)[0]})' if (doc := report.__doc__) else ''
                print(f"\n{report}{doc}\n{report(files_paths)}\n")


if __name__ == '__main__':
    try:
        main()
    except CLIError:
        pass
