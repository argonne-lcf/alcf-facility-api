import base64
from datetime import datetime, timezone

from fastapi import HTTPException
from starlette.status import (
    HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_CONTENT,
    HTTP_500_INTERNAL_SERVER_ERROR,
)
from app.routers.compute import models as compute_models
from alcf.compute.graphql import models as graphql_models
from typing import Any, List


# Job submission default values
DEFAULT_TASK_RESOURCES_SLOTS = {
    "polaris": 64,
    "sirius": 64,
    "crux": 256,
    "edith": 1,
    "aurora": 208,
}

# Job state mapping
PBS_STATE_FROM_IRI_STATE = {
    compute_models.JobState.NEW.value: [1, 14],
    compute_models.JobState.HELD.value: [2, 3],
    compute_models.JobState.QUEUED.value: [0, 8],
    compute_models.JobState.ACTIVE.value: [5, 6, 7, 9],
    compute_models.JobState.COMPLETED.value: [10],
    compute_models.JobState.CANCELED.value: [12, 13],
    compute_models.JobState.FAILED.value: [4, 11],
}
SUPPORTED_IRI_STATES = list(PBS_STATE_FROM_IRI_STATE.keys())

# Map from GraphQL JobTasksResources field name to PBS-qstat-style resources_used key
RESOURCES_USED_FIELD_MAPPING = {
    "wallClockTime": "walltime",
    "cpuTime": "cput",
    "cpuPercentage": "cpupercent",
    "physicalMemory": "mem",
    "virtualMemory": "vmem",
    "slots": "ncpus",
    "gpus": "ngpus",
}

# errorCode to HTTP code mapping
HTTP_CODE_FROM_PBS_ERROR = {
    # 403
    "Access to queue is denied": HTTP_403_FORBIDDEN,
    "is not member of project": HTTP_403_FORBIDDEN,
    # 404
    "Reason: not found": HTTP_404_NOT_FOUND,
    "Unknown queue": HTTP_404_NOT_FOUND,
    # 409
    "Job has finished": HTTP_409_CONFLICT,
    "Request invalid for state of job": HTTP_409_CONFLICT,
    # 422
    "Job violates queue and/or server resource limits": HTTP_422_UNPROCESSABLE_CONTENT,
    "Invalid filesystem identifiers": HTTP_422_UNPROCESSABLE_CONTENT,
    "'s per-user limit": HTTP_422_UNPROCESSABLE_CONTENT,
    "'s per-project limit": HTTP_422_UNPROCESSABLE_CONTENT,
    "'s per-group limit": HTTP_422_UNPROCESSABLE_CONTENT,
}

# Get nested value
def get_nested_value(obj, path):
    """
    Get a nested value from an object using dot notation.
    Returns None if any part of the path is None or doesn't exist.
    """
    try:
        for attr in path.split('.'):
            if obj is None:
                return None
            obj = getattr(obj, attr, None)
        return obj
    
    # Error message if something goes wrong
    except Exception as e:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not get nested value for IRI -> GraphQL conversion: {e}"
        )


# Set nested value
def set_nested_value(data: dict, path: str, value: Any) -> dict:
    """Set a value in a nested dictionary structure using dot notation."""

    # Don't do anythin if the value is None
    if value is None:
        return data

    # Get list of keys to navitage through the dictionary
    keys = path.split('.')
    
    # Navigate/create the nested structure
    current = data
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    
    # Set the final value
    current[keys[-1]] = value

    # Return the modified data
    return data


# Format dictionary name/value entries
def format_name_value_entries(input_dict: dict) -> list[dict]:
    """Convert dictionary into a list of {'name': ..., 'value': ...} dictionaries."""
    name_value_dict = []
    for name, value in input_dict.items():
        name_value_dict.append(
            {
                "name": name,
                "value": value
            }
        )
    if name_value_dict:
        return name_value_dict
    else:
        return None


# Parse list of name/value entries into dictionary
def parse_name_value_entries(entries: list[dict]) -> dict:
    """Convert a list of {'name': ..., 'value': ...} dictionaries into a single dictionary."""
    if not entries:
        return None
    result = {entry["name"]: entry.get("value") for entry in entries if entry.get("name") is not None}
    return result if result else None


# Format custom resources
def format_custom_resources(iri_jobspec: compute_models.JobSpec) -> str:
    if iri_jobspec.attributes:
        if iri_jobspec.attributes.custom_attributes:
            return format_name_value_entries(iri_jobspec.attributes.custom_attributes)


# Format environment
def format_env(iri_jobspec: compute_models.JobSpec) -> str:
    if iri_jobspec.environment:
        return format_name_value_entries(iri_jobspec.environment)
    

# Get node count
def get_node_count(iri_jobspec: compute_models.JobSpec) -> int:
    if iri_jobspec.resources and iri_jobspec.resources.node_count:
        return iri_jobspec.resources.node_count
    else:
        return 1


# Get default slots
def get_default_slots(resource_name: str) -> int:
    try:
        return DEFAULT_TASK_RESOURCES_SLOTS[resource_name.lower()]
    except Exception:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Default GraphQL value for 'slots' not available for {resource_name}."
        )


# Get CPU count per compute node
def get_cpu_per_node(iri_jobspec: compute_models.JobSpec, resource_name: str) -> int:
    max_cpu_per_node = get_default_slots(resource_name)
    if iri_jobspec.resources and iri_jobspec.resources.cpu_cores_per_process:
        if iri_jobspec.resources.cpu_cores_per_process > max_cpu_per_node:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"'cpu_cores_per_process' must be at most {max_cpu_per_node} for {resource_name}."
            )
        return iri_jobspec.resources.cpu_cores_per_process
    return max_cpu_per_node


# Format task count
def format_task_count(iri_jobspec: compute_models.JobSpec) -> dict:
    node_count = get_node_count(iri_jobspec)
    return {
        "min": node_count,
        "max": node_count
    }


# Format tasks resources
def format_tasks_resources(iri_jobspec: compute_models.JobSpec, resource_name: str) -> List[dict]:
    node_count = get_node_count(iri_jobspec)
    tasks_resources = [
        {
            "index": f"0-{node_count-1}" if node_count > 1 else "0",
            "slots": get_cpu_per_node(iri_jobspec, resource_name)
        }
    ]
    memory = iri_jobspec.resources.memory if iri_jobspec.resources else None
    if memory:
        tasks_resources[0]["memory"] = memory
    return tasks_resources


# Get GraphQL Job from IRI JobSpec
def get_graphql_job_from_iri_jobspec(
    iri_jobspec: compute_models.JobSpec,
    resource_name: str
) -> graphql_models.Job:
    """Convert an IRI JobSpec to a GraphQL Job model."""

    # Define mapping ('graphql_job':'iri_job')
    field_mapping = {
        'name': 'name',
        'remoteCommand': 'executable',
        'commandArgs': lambda js: js.arguments if js.arguments else None,
        'workDir': 'directory',
        'errorPath': 'stderr_path',
        'outputPath': 'stdout_path',
        'env': lambda js: format_env(js),
        'resourcesRequested.jobResources.wallClockTime': lambda js: js.attributes.duration if js.attributes and js.attributes.duration else None,
        'resourcesRequested.jobResources.customResources': lambda js: format_custom_resources(js) if js.attributes else None,
        'resourcesRequested.taskCount': lambda js: format_task_count(js),
        'resourcesRequested.tasksResources': lambda js: format_tasks_resources(js, resource_name),
        'queue.name': lambda js: js.attributes.queue_name if js.attributes else None,
        'accountingId': lambda js: js.attributes.account if js.attributes else None,
    }
    
    # Apply mapping
    graphql_data = generate_dictionary_from_mapping(iri_jobspec, field_mapping)

    # Validate data
    graphql_job = graphql_models.Job(**graphql_data)

    # Prepare shell comand if needed
    graphql_job = normalize_shell_command(graphql_job)

    # Return the GraphQL Job object
    return graphql_job


def normalize_shell_command(graphql_job: graphql_models.Job) -> graphql_models.Job:
    """Switch to shellPath/scriptContent if /bin/bash command is multi-line.
    """
    if graphql_job.commandArgs and graphql_job.remoteCommand == "/bin/bash":

        # Validate /bin/bash IRI inputs
        if len(graphql_job.commandArgs) != 2:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail="List of arguments for /bin/bash must have a length of 2."
            )

        # Split flags from commands
        flags, commands = graphql_job.commandArgs[0], graphql_job.commandArgs[1]

        # Switch to shellPath and scriptContent if commands include multiple lines
        if "\n" in commands:
            script = _build_script_with_flags(flags, commands)
            graphql_job.shellPath = graphql_job.remoteCommand
            graphql_job.scriptContent = base64.urlsafe_b64encode(script.encode("utf-8")).decode("ascii")
            graphql_job.remoteCommand = None
            graphql_job.commandArgs = None

    return graphql_job


def _build_script_with_flags(flags: str, commands: str) -> str:
    """Build a bash script body that preserves `commandArgs[0]` flags."""

    # Reject embedded shebang lines: they would be silently ignored as comments
    if commands.lstrip().startswith("#!"):
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail=(
                "Multi-line commands must not start with a shebang ('#!') "
                "since the shebang is generated from commandArgs[0]. "
                "Pass flags in commandArgs[0] (e.g. '-lc'), not inside commandArgs[1]."
            ),
        )

    # No flags to preserve: just return the body unchanged.
    if not flags or flags in ("-c", "--"):
        return commands

    # Validate command arguments to make sure they are short-flags
    if not flags.startswith("-") or flags.startswith("--") or " " in flags:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot convert bash arguments '{flags}' to a script: only "
                "short-flag clusters (e.g. '-lc', '-lec') are supported for "
                "multi-line commands."
            ),
        )

    # Remove c flag for #!/bin/bash (not needed when running scripts)
    shebang_flags = flags[1:].replace("c", "")

    if not shebang_flags:
        return commands

    # Add the shebang on the first line of the commands
    return f"#!/bin/bash -{shebang_flags}\n{commands}"


# Build resources_used dictionary from GraphQL resourcesUsed.jobResources
def build_resources_used(graphql_job: graphql_models.Job) -> dict:
    """Flatten GraphQL resourcesUsed.jobResources into a PBS-qstat-style resources_used dict."""
    used = graphql_job.resourcesUsed
    if not used or not used.jobResources:
        return None
    resources_used = {
        pbs_key: getattr(used.jobResources, gql_field)
        for gql_field, pbs_key in RESOURCES_USED_FIELD_MAPPING.items()
        if getattr(used.jobResources, gql_field) is not None
    }
    return resources_used if resources_used else None


# Convert a PBS microsecond epoch timestamp into a human-readable ISO-8601 UTC string
def format_epoch_micros(micros: int) -> str:
    """Convert an epoch value in microseconds into an ISO-8601 UTC string (e.g. 2026-12-11T01:41:09Z)."""
    if not micros:
        return None
    return datetime.fromtimestamp(micros / 1_000_000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Strip "host:" prefix from a PBS path (e.g. "host.example.com:/home/u/out" -> "/home/u/out")
def strip_host_prefix(path: str) -> str:
    """Return path without the leading "host:" prefix; fall back to the original if the split does not yield a non-empty path."""
    if not path or ":" not in path:
        return path
    _, _, remainder = path.partition(":")
    return remainder if remainder else path


# Build status.meta_data dictionary from GraphQL Job
def build_job_meta_data(graphql_job: graphql_models.Job) -> dict:
    """Build a scheduler-side meta_data dictionary from a GraphQL Job."""

    # Strip "@host" suffix from owner since the host varies per request initiator
    owner = graphql_job.owner.split("@", 1)[0] if graphql_job.owner else None

    # Collect allocated machine names (hostnames of nodes running the job)
    allocated_machines = (
        [m.name for m in graphql_job.allocatedMachines if m.name]
        if graphql_job.allocatedMachines else None
    ) or None

    # Assemble candidate entries (fields duplicated in job_spec are omitted)
    candidates = {
        "owner": owner,
        "comment": graphql_job.comment,
        "priority": graphql_job.priority,
        "hold_type": graphql_job.holdType,
        "rerunnable": graphql_job.rerunnable,
        "session_id": graphql_job.sessionId,
        "submit_time": format_epoch_micros(graphql_job.submitTime),
        "start_time": format_epoch_micros(graphql_job.startTime),
        "end_time": format_epoch_micros(graphql_job.endTime),
        "eligible_time": format_epoch_micros(graphql_job.eligibleTime),
        "modified_time": format_epoch_micros(graphql_job.modifiedTime),
        "allocated_machines": allocated_machines,
        "resources_used": build_resources_used(graphql_job),
    }

    # Strip None entries so clients only see what PBS actually returned
    meta_data = {k: v for k, v in candidates.items() if v is not None}
    return meta_data if meta_data else None


# Get IRI Job from GraphQL Job
def get_iri_job_from_graphql_job(
    graphql_job: graphql_models.Job,
    include_spec: bool = False,
) -> compute_models.Job:
    """Convert a GraphQL Job to an IRI Job."""
    
    # Define mapping ('iri_job':'graphql_job')
    field_mapping = {
        'id': 'jobId',
        'status.state': lambda j: get_iri_state_from_pbs_state(graphql_job.status.state) if j.status and j.status.state is not None else None,
        'status.exit_code': lambda j: j.status.exitStatus if j.status else None,
    }

    # Only include meta_data when the full spec is requested
    if include_spec:
        field_mapping['status.meta_data'] = lambda j: build_job_meta_data(j)

    # Apply mapping
    iri_data = generate_dictionary_from_mapping(graphql_job, field_mapping)

    # Attach full job spec if requested, otherwise fall back to queue/account only
    if include_spec:
        iri_data['job_spec'] = get_iri_jobspec_from_graphql_job(graphql_job)
    else:
        iri_data = set_nested_value(iri_data, 'job_spec.attributes.queue_name', graphql_job.queue.name if graphql_job.queue else None)
        iri_data = set_nested_value(iri_data, 'job_spec.attributes.account', graphql_job.accountingId)

    # Create and return the IRI Job object
    return compute_models.Job(**iri_data)


# Get node count from GraphQL resourcesRequested
def get_node_count_from_graphql_job(graphql_job: graphql_models.Job) -> int:
    """Return node count from GraphQL taskCount (prefer max, fallback to min)."""
    resources = graphql_job.resourcesRequested
    if not resources or not resources.taskCount:
        return None
    return resources.taskCount.max or resources.taskCount.min


# Get first tasks resources entry
def get_first_tasks_resources(graphql_job: graphql_models.Job) -> graphql_models.TasksResource:
    """Return the first tasksResources entry (if any)."""
    resources = graphql_job.resourcesRequested
    if not resources or not resources.tasksResources:
        return None
    return resources.tasksResources[0]


# Get custom attributes dictionary from GraphQL jobResources
def get_custom_attributes_from_graphql_job(graphql_job: graphql_models.Job) -> dict:
    """Return dictionary of custom attributes from GraphQL jobResources.customResources."""
    resources = graphql_job.resourcesRequested
    if not resources or not resources.jobResources or not resources.jobResources.customResources:
        return None
    return parse_name_value_entries(resources.jobResources.customResources)


# Get IRI JobSpec from GraphQL Job
def get_iri_jobspec_from_graphql_job(graphql_job: graphql_models.Job) -> compute_models.JobSpec:
    """
    Convert a GraphQL Job to an IRI JobSpe.
    Only fields present in the PBS allowed-field whitelist are exposed. User-side
    details such as executable, arguments, working directory, stdin path, and
    environment variables are intentionally omitted.
    """

    # Define mapping ('iri_jobspec':'graphql_job')
    field_mapping = {
        'name': 'name',
        'stdout_path': lambda j: strip_host_prefix(j.outputPath),
        'stderr_path': lambda j: strip_host_prefix(j.errorPath),
        'resources.node_count': lambda j: get_node_count_from_graphql_job(j),
        'resources.cpu_cores_per_process': lambda j: get_first_tasks_resources(j).slots if get_first_tasks_resources(j) else None,
        'attributes.duration': lambda j: j.resourcesRequested.jobResources.wallClockTime if j.resourcesRequested and j.resourcesRequested.jobResources else None,
        'attributes.queue_name': lambda j: j.queue.name if j.queue else None,
        'attributes.account': lambda j: j.accountingId,
        'attributes.custom_attributes': lambda j: get_custom_attributes_from_graphql_job(j),
    }

    # Apply mapping
    iri_data = generate_dictionary_from_mapping(graphql_job, field_mapping)

    # Create and return the IRI JobSpec object
    return compute_models.JobSpec(**iri_data)


# Generate dictionary from mapping
def generate_dictionary_from_mapping(source_model: Any, field_mapping: dict) -> dict:
    """Create a dictionary from nested mapping instructions"""

    # Declare the data dictionary
    destination_data = {}
    
    # For each mapping ...
    for target_path, source in field_mapping.items():

        # Extract value from source
        if callable(source):
            value = source(source_model)
        else:
            value = get_nested_value(source_model, source)
        
        # Set value in the destination dictionary
        destination_data = set_nested_value(destination_data, target_path, value)

    # Return the dictionary
    return destination_data

    
# Get IRI job state from PBS state
def get_iri_state_from_pbs_state(state: int) -> str:
    """Return the IRI Facility API compliant state from a PBS GraphQL state."""

    # Known states
    if state in [1, 14]:
        return compute_models.JobState.NEW.value
    elif state in [2, 3]:
        return compute_models.JobState.HELD.value
    elif state in [0, 8]:
        return compute_models.JobState.QUEUED.value
    elif state in [5, 6, 7, 9]:
        return compute_models.JobState.ACTIVE.value
    elif state in [10]:
        return compute_models.JobState.COMPLETED.value
    elif state in [12, 13]:
        return compute_models.JobState.CANCELED.value
    elif state in [4, 11]:
        return compute_models.JobState.FAILED.value

    # Unknown state
    else:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PBS job state {state} not supported."
        )


# Get IRI job state from PBS state
def get_pbs_state_from_iri_state(state: str) -> List[int]:
    """Return the list of PBS states that are compliant with IRI API state."""

    # Known states
    if state in SUPPORTED_IRI_STATES:
        return PBS_STATE_FROM_IRI_STATE[state]

    # Unknown state
    else:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail=f"Job state '{state}' not supported. Supported states: {SUPPORTED_IRI_STATES}."
        )


# Get HTTP code from PBS error
def get_http_code_from_pbs_error(error_message: str) -> int:
    """Return HTTP status code from GraphQL errorMessage (500 if not supported yet)."""
    if error_message:
        return next(
            (code for pattern, code in HTTP_CODE_FROM_PBS_ERROR.items() if pattern in error_message),
            HTTP_500_INTERNAL_SERVER_ERROR
        )
    else:
        return HTTP_500_INTERNAL_SERVER_ERROR
