from collections.abc import Iterable
from pathlib import Path

## Cannot import through src due to objects duplicating (and failing equality)
# noinspection PyUnresolvedReferences
from utils import ReportBase


class Clickbait(ReportBase):
    """click-through rate (ctr) > 15% and retention rate < 40%, sorted by desc ctr"""
    def __call__(self, file_paths: Iterable[Path]) -> str:
        # Get headers and columns names for usage in code
        (title, ctr, retention_rate), headers = zip(*enumerate(('title', 'ctr', 'retention_rate')))

        # Parse and handle data in accordance with the terms of the report
        data = self.get_data(
            file_paths,
            typecast_cols={float: (ctr, retention_rate)},
            filter_cols=headers,
            filter_rows=lambda row: row if row[ctr] > 15 and row[retention_rate] < 40 else None,
            sort_col=ctr
        )

        # Prepare table for print
        return self.format(data, headers)
