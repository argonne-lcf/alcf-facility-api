from pathlib import Path

import pytest
from pydantic import ValidationError

from alcf.filesystem.validation import CpInputData, MvInputData


@pytest.mark.parametrize("model", [CpInputData, MvInputData])
def test_accepts_valid_source_and_destination(model):
    source = "/home/example/source.txt"
    destination = "/home/example/destination.txt"
    result = model(path=source, target_path=destination)
    assert result.path == Path(source)
    assert result.target_path == Path(destination)


@pytest.mark.parametrize("model", [CpInputData, MvInputData])
@pytest.mark.parametrize("field", ["path", "target_path"])
def test_rejects_invalid_format_on_either_path(model, field):
    paths = {
        "path": "/home/example/source.txt",
        "target_path": "/home/example/destination.txt",
    }
    paths[field] = "/home/example/invalid name.txt"

    with pytest.raises(ValidationError, match="Path contains forbidden characters") as exc:
        model(**paths)
    assert [error["loc"] for error in exc.value.errors()] == [(field,)]
