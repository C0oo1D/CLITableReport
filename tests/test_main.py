# Note: not full tests due to time limit (5 days on project)

from pathlib import Path

from pytest import mark, param

from tests.checks import check, endswith, is_equal, is_instance, get_item
from tests.data import clickbate_report, test_dirs, cli_args, Result, Error
from tests.data_main.clickbait_ import Clickbait

## Cannot import through src due to objects duplicating (and failing equality)
# noinspection PyUnresolvedReferences
from main import parse_cli, get_reports, main


def run(mp, **kwargs):
    mp.setattr("sys.argv", ['main.py'] + [x for k, v in kwargs.items() for x in [cli_args[k], v]])


def test_parse_cli_defaults(monkeypatch):
    run(monkeypatch)
    cli = parse_cli(Path('files_dir'), Path('reports_dir'))
    assert Result.default_args == {attr: getattr(cli, attr) for attr in cli_args}


@mark.parametrize("result, path, sub_reports", [
    param(Error.w_module, Path('not_exists'), False, id='Wrong module path'),
    param(Error.w_module_sub, Path('tests/data_misc/empty.py'), False, id='Wrong module'),
    param(get_item(0, is_instance(Clickbait)), Path('tests/data_main/clickbait_.py'), True,
          id='Correct module'),
])
def test_get_reports_errors(result, path, sub_reports):
    with check(result):
        assert result(get_reports(path, sub_reports))


@mark.parametrize("result, kwargs", [
    param(is_equal(Result.data_main_123), test_dirs, id='Args files_dir and reports_dir'),
    param(endswith(Result.cb_123), clickbate_report, id='Original clickbait.py report'),
    param(Error.w_files, {'files': 'file.csv'}, id='Wrong file'),
    param(Error.w_report, {'report': 'report1'}, id='Wrong report'),
    param(Error.w_files, {'files': 'file.csv', 'report': 'report1'}, id='Wrong file and report'),
    param(Error.w_files_dir, {'files_dir': 'tests/data_misc'}, id='Wrong files_dir'),
    param(Error.w_reports_dir, {'reports_dir': 'tests/data_empty'}, id='Wrong reports_dir'),
    param(Error.ni_sub_report, {'files_dir': 'tests/data_main', 'report': 'clickbait::Clickbait',
                                **test_dirs}, id='Select sub-report'),
])
def test_main(capsys, monkeypatch, result, kwargs: dict):
    with check(result):
        run(monkeypatch, **kwargs)
        main()
        assert result(capsys.readouterr().out)
