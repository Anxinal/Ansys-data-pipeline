"""Snapshot to_test.txt and prepare a unique run using the configured CAD design."""
import os
from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace
import configs
from Chips.Generators.FileSectionGenerator import FileSectionGenerator
from main import check_settings


def prepare(root):
    source = Path(root)/'to_test.txt'
    text = source.read_text(encoding='utf-8')
    rows = FileSectionGenerator.read_rows(source)
    if not rows:
        raise ValueError('to_test.txt contains no generation targets')
    values = {name:getattr(configs,name) for name in dir(configs) if name.isupper()}
    values.update(RUN_MODE='sections',FIELD_QUANTITY='J',SECTIONS_FILE=str(source),SOLVE=True)
    options = SimpleNamespace(**values)
    check_settings(options)
    parent = Path(options.DEFAULT_OUTPUT_DIR).resolve()
    parent.mkdir(parents=True,exist_ok=True)
    output = Path(mkdtemp(prefix='AllFields_',dir=parent))
    snapshot = output/'input.txt'
    snapshot.write_text(text,encoding='utf-8')
    options.SECTIONS_FILE,options.DEFAULT_OUTPUT_DIR = str(snapshot),output
    temp = output/'temp'
    temp.mkdir()
    os.environ.update(TEMP=str(temp),TMP=str(temp),PYAEDT_USE_PRE_GRPC_ARGS='True')
    return options,output
