import httpx
import json
from json.decoder import JSONDecodeError
from fastapi import HTTPException
from app.types.user import User
from alcf.compute.graphql import models as graphql_models
from alcf.endpoints import get_endpoint
from alcf.enums import EndpointType, APIComponent, AllType
from alcf.config import GRAPHQL_HTTPX_TRUST_ENV
from starlette.status import (
    HTTP_400_BAD_REQUEST, 
    HTTP_408_REQUEST_TIMEOUT,
    HTTP_500_INTERNAL_SERVER_ERROR,
)


# Build GraphQL createJob payload
def build_create_job_payload(input: dict) -> dict:
    return {
        "query": get_create_job_mutation(),
        "variables": {
            "input": input
        }
    }


def get_create_job_mutation() -> str:
    """Return static job submission GraphQL query with expected 'input' variable."""
    return """
        mutation CreateJob($input: JobInput!) {
            createJob(input: $input) {
                node {
                    jobId
                    status {
                        state
                        exitStatus
                    }
                }
                error {
                    errorCode
                    errorMessage
                }
            }
        }
    """


def build_list_jobs_payload(filters: dict) -> dict:
    return {
        "query": get_list_jobs_query(),
        "variables": {
            "filter": filters
        }
    }


def get_list_jobs_query() -> str:
    """Return static job list GraphQL query with expected 'filter' variable."""
    return """
        query ListJobs($filter: JobsFilter!) {
            jobs(filter: $filter) {
                edges {
                    node {
                        jobId
                        status {
                            state
                            exitStatus
                        }
                        owner
                        queue {
                            name
                        }
                        accountingId
                        name
                        errorPath
                        outputPath
                        comment
                        priority
                        holdType
                        rerunnable
                        sessionId
                        submitHost
                        submitTime
                        startTime
                        endTime
                        eligibleTime
                        modifiedTime
                        allocatedMachines {
                            name
                        }
                        resourcesRequested {
                            taskCount {
                                min
                                max
                            }
                            tasksResources {
                                slots
                            }
                            jobResources {
                                wallClockTime
                                customResources {
                                    name
                                    value
                                }
                            }
                        }
                        resourcesUsed {
                            jobResources {
                                wallClockTime
                                cpuTime
                                cpuPercentage
                                physicalMemory
                                virtualMemory
                                slots
                                gpus
                            }
                        }
                    }
                }
            }
        }
    """


def build_cancel_job_payload(job_id: str) -> dict:
    return {
        "query": get_cancel_job_mutation(),
        "variables": {
            "jobId": job_id
        }
    }


def get_cancel_job_mutation() -> str:
    """Return static cancel job GraphQL mutation with expected 'jobId' variable."""
    return """
        mutation CancelJob($jobId: String!) {
            deleteJob(jobId: $jobId, input: {}) {
                node {
                    jobId
                }
                error {
                    jobId
                    errorCode
                    errorMessage
                }
            }
        }
    """


# Build GraphQL updateJob payload
def build_update_job_payload(
    input: dict,
    job_id: str,
) -> dict:
    return {
        "query": get_update_job_mutation(),
        "variables": {
            "jobId": job_id,
            "input": input
        }
    }


def get_update_job_mutation() -> str:
    """Return static update job GraphQL mutation with expected 'jobId' and 'input' variables."""
    return """
        mutation UpdateJob($jobId: String!, $input: JobInput!) {
            updateJob(jobId: $jobId, input: $input) {
                node {
                    jobId
                    status {
                        state
                        exitStatus
                    }
                }
                error {
                    errorCode
                    errorMessage
                }
            }
        }
    """


# Post GraphQL
async def post_graphql(
    json: dict,
    access_token: str = None,
    url: str = None,
    ):
    """Generic command to send post requests to GraphQL."""

    # Generate request headers
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # Submit request to GraphQL API 
    try:
        async with httpx.AsyncClient(trust_env=GRAPHQL_HTTPX_TRUST_ENV) as client:
            response = await client.post(url, json=json, headers=headers, timeout=10)
            response = response.json()
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=HTTP_408_REQUEST_TIMEOUT,
            detail="Compute query timed out."
        )
    except JSONDecodeError as e:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compute query response could not be parsed: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compute query failed: {e}"
        )
        
    # Return the response (already parsed)
    return response


# Validate Job responses from GraphQL
def validate_job_response(data: dict) -> graphql_models.JobResponse:
    
    # Convert the targeted subset into a JobRequest object
    try:
        return graphql_models.JobResponse(**data)
    
    # Error message if something goes wrong
    except Exception as e:
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compute query response could not be validated: {e}"
        )


# Get GraphQL URL
def get_graphql_url(resource_name: str) -> str:

    # Extract GraphQL endpoint for the targetted resource
    graphql_endpoint = get_endpoint(
        api_component=APIComponent.COMPUTE.value,
        resource_name=resource_name,
        operation=AllType.ALL.value
    )

    # Return GraphQL URL
    if graphql_endpoint.endpoint_type == EndpointType.PBS_GRAPHQL.value:    
        return graphql_endpoint.url
    else:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST, 
            detail=f"Endpoint for {resource_name} is not a PBS GraphQL endpoint."
        )