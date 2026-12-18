"""Test normalization of stdout and stderr paths from PBS GraphQL."""

import pytest

from alcf.compute.graphql.converters import get_iri_job_from_graphql_job, strip_host_prefix
from alcf.compute.graphql.models import Job


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("submit.example.org:/tmp/job.out", "/tmp/job.out"),
        ("submit:/tmp/run:1.out", "/tmp/run:1.out"),
        ("/tmp/run:1.out", "/tmp/run:1.out"),
        ("logs/run:/1.out", "logs/run:/1.out"),
        ("run:1.out", "run:1.out"),
        ("archive.example.org:results/out", "archive.example.org:results/out"),
        ("submit:", "submit:"),
        ("", ""),
        (None, None),
    ],
)
def test_strip_host_prefix_preserves_colons_inside_paths(path, expected):
    assert strip_host_prefix(path) == expected


def test_include_spec_normalizes_stdout_and_stderr():
    job = Job.model_validate(
        {
            "jobId": "123.pbs",
            "status": {"state": 0},
            "outputPath": "submit.example.org:/tmp/run:1.out",
            "errorPath": "/tmp/run:1.err",
        }
    )

    enriched = get_iri_job_from_graphql_job(job, include_spec=True).model_dump(exclude_unset=True)
    assert enriched["job_spec"] == {
        "stdout_path": "/tmp/run:1.out",
        "stderr_path": "/tmp/run:1.err",
    }
    assert enriched["status"] == {"state": "queued"}
    assert "job_spec" not in get_iri_job_from_graphql_job(job).model_dump(exclude_unset=True)
