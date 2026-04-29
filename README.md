## Simple CLI Table Report printer

### Getting uv
Details: https://docs.astral.sh/uv/getting-started/installation/

### Installing

```sh
uv sync
```

### Run examples

```sh
uv run src/main.py  # works when *.csv files in src/files
uv run src/main.py --files stats1.csv stats2.csv --report clickbait  # works when *.csv files in src/files
uv run src/main.py --files-dir tests/data_main  # change default dir to tests files
```
Paths of files can be absolute - then no default dir needed, reports can be also provided as paths
```
uv run src/main.py --files <absolute path>/stats1.csv <absolute path>/stats2.csv --report <absolute path>/clickbait.py
```

### Testing

```sh
uv run pytest
```

### Note
This is a simple project, completed in 5 days - tests is not full, and must be expanded. 
Commands checked on Windows and Linux (wsl). 
For details run cli help
```
uv run src/main.py -h
```
