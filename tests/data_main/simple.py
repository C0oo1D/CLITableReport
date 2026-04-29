from collections.abc import Iterable
from pathlib import Path

## Cannot import through src due to objects duplicating (and failing equality)
# noinspection PyUnresolvedReferences
from utils import ReportBase


class TooClicked(ReportBase):
    """click-through rate (ctr) >= 25%"""
    def __call__(self, file_paths: Iterable[Path]) -> str:
        # Get headers and columns names for usage in code
        (title, ctr, _), headers = zip(*enumerate(('title', 'ctr', 'retention_rate')))

        # Parse and handle data in accordance with the terms of the report
        data = self.get_data(
            file_paths,
            typecast_cols={float: ctr},
            filter_cols=headers,
            filter_rows=lambda row: row if row[ctr] >= 25 else None
        )

        # Prepare table for print
        return self.format(data, headers)


class ShowAllRows(ReportBase):
    """show all rows in common-style headers"""
    def __call__(self, file_paths: Iterable[Path]) -> str:
        headers = ('title', 'ctr', 'retention_rate')

        # Parse and handle data in accordance with the terms of the report
        data = self.get_data(file_paths, filter_cols=headers)

        # Prepare table for print
        return self.format(data, headers)
