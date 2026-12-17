"""
Unit tests for alcf.compute.graphql.converters.get_http_code_from_pbs_error,
added in PR #119 (graphql-error-propagation-v1).

Run against the real module (no mocking of the function under test) with
the project's actual dependencies installed, e.g.:

    pytest alcf/tests/test_pbs_error_http_mapping.py -v

from the repo root, with the project's dependencies installed (see
pyproject.toml / `pip install -e .`) plus pytest itself, which is not
yet a listed dependency of this project (see alcf/tests/requirements.txt).
"""

import pytest
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR

from alcf.compute.graphql.converters import (
    HTTP_CODE_FROM_PBS_ERROR,
    get_http_code_from_pbs_error,
)


# One case per defined pattern, using a realistic surrounding message
# (the real errorMessage is rarely just the bare pattern).
MATCHED_CASES = [
    ("Access to queue is denied for project foo", 403),
    ("User bar is not member of project foo", 403),
    ("qstat: 79850.pbs Reason: not found", 404),
    ("Unknown queue: workq", 404),
    ("Job has finished, use -x or -H to see it", 409),
    ("Request invalid for state of job 12345.pbs", 409),
    ("Job violates queue and/or server resource limits for walltime", 422),
    ("Invalid filesystem identifiers provided in request", 422),
    ("Submission would exceed queue generic's per-user limit of 5", 422),
    ("Submission would exceed queue capacity's per-project limit of 2", 422),
    ("Submission would exceed queue debug's per-group limit of 3", 422),
]

UNMATCHED_CASES = [
    "Some totally unrecognized PBS error text",
    "connection refused",
]


@pytest.mark.parametrize("error_message, expected_status", MATCHED_CASES)
def test_known_pbs_error_patterns_map_to_expected_status(error_message, expected_status):
    assert get_http_code_from_pbs_error(error_message) == expected_status


@pytest.mark.parametrize("error_message", UNMATCHED_CASES)
def test_unrecognized_pbs_error_falls_back_to_500(error_message):
    assert get_http_code_from_pbs_error(error_message) == HTTP_500_INTERNAL_SERVER_ERROR


@pytest.mark.parametrize("error_message", ["", None])
def test_empty_or_missing_error_message_falls_back_to_500(error_message):
    assert get_http_code_from_pbs_error(error_message) == HTTP_500_INTERNAL_SERVER_ERROR


def test_every_mapping_entry_is_exercised_by_a_matched_case():
    """Guards against the pattern table and the test table silently drifting apart."""
    exercised = {msg for msg, _ in MATCHED_CASES}
    for pattern in HTTP_CODE_FROM_PBS_ERROR:
        assert any(pattern in msg for msg in exercised), (
            f"No test case contains pattern {pattern!r}; add one so this "
            f"mapping entry has coverage."
        )


def test_no_pattern_is_a_substring_of_another_pattern():
    """
    If this ever fails, dict iteration order (insertion order) silently
    decides which status code wins for messages that match more than one
    pattern -- worth an explicit comment in the source if it becomes true.
    """
    patterns = list(HTTP_CODE_FROM_PBS_ERROR)
    for i, pattern_a in enumerate(patterns):
        for j, pattern_b in enumerate(patterns):
            if i != j:
                assert pattern_a not in pattern_b, (
                    f"{pattern_a!r} is a substring of {pattern_b!r}; "
                    f"ambiguous match order"
                )


def test_return_type_is_int():
    """
    get_http_code_from_pbs_error returns an int (matching
    HTTP_CODE_FROM_PBS_ERROR's values and HTTP_500_INTERNAL_SERVER_ERROR)
    and is now annotated `-> int` to match. Keeping this as a regression
    guard on the runtime behavior itself.
    """
    assert isinstance(get_http_code_from_pbs_error("Unknown queue"), int)
