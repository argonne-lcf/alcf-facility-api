from pydantic import BaseModel
from typing import List, Optional

class JobTasksResources(BaseModel):
    index: Optional[str] = ""
    wallClockTime: Optional[int] = None
    cpuTime: Optional[int] = None
    cpuPercentage: Optional[float] = None
    physicalMemory: Optional[int] = None
    virtualMemory: Optional[int] = None
    slots: Optional[int] = None
    gpus: Optional[int] = None
    customResources: Optional[list[dict[str,str]]] = None

class TasksResource(BaseModel):
    index: Optional[str] = None
    slots: Optional[int] = None

class TaskCount(BaseModel):
    min: Optional[int] = None
    max: Optional[int] = None

class JobResources(BaseModel):
    peName: Optional[str] = None
    jobResources: Optional[JobTasksResources] = JobTasksResources()
    taskCount: Optional[TaskCount] = None
    tasksResources: Optional[List[TasksResource]] = None

class JobStatus(BaseModel):
    state: Optional[int] = None
    exitStatus: Optional[int] = None

class Queue(BaseModel):
    name: Optional[str] = None

class AllocatedMachine(BaseModel):
    name: Optional[str] = None

class Job(BaseModel):
    jobId: Optional[str] = None
    status: Optional[JobStatus] = None
    owner: Optional[str] = None
    remoteCommand: Optional[str] = None
    commandArgs: Optional[List[str]] = None
    shellPath: Optional[str] = None
    scriptContent: Optional[str] = None
    workDir: Optional[str] = None
    env: Optional[list[dict[str,str]]] = None
    resourcesRequested: Optional[JobResources] = None
    resourcesUsed: Optional[JobResources] = None
    queue: Optional[Queue] = None
    name: Optional[str] = None
    errorPath: Optional[str] = None
    outputPath: Optional[str] = None
    accountingId: Optional[str] = None
    comment: Optional[str] = None
    priority: Optional[int] = None
    holdType: Optional[str] = None
    rerunnable: Optional[bool] = None
    sessionId: Optional[int] = None
    submitHost: Optional[str] = None
    submitTime: Optional[int] = None
    startTime: Optional[int] = None
    endTime: Optional[int] = None
    eligibleTime: Optional[int] = None
    modifiedTime: Optional[int] = None
    allocatedMachines: Optional[List[AllocatedMachine]] = None

class ErrorResponse(BaseModel):
    errorCode: int
    errorMessage: str

class JobResponse(BaseModel):
    node: Optional[Job] = None
    error: Optional[ErrorResponse] = None

class QueryJobsFilter(BaseModel):
    withHistoryJobs: Optional[bool] = False
    jobIds: Optional[List[str]] = None
    owner: Optional[str] = None
    states: Optional[List[int]] = None
    queue: Optional[str] = None
    accountingId: Optional[str] = None
