import random
from datetime import datetime, timedelta

from perseus.datamanager import DatabaseManager, Job, JobState

_JOB_NAME_POOL = [
    "md_simulation",
    "training_run",
    "cfd_solver",
    "genome_assembly",
    "matrix_mult",
    "dft_calc",
    "climate_model",
    "fft_benchmark",
    "montecarlo",
    "image_pipeline",
    "graph_analysis",
    "protein_fold",
]

_FINISHED_STATES = [
    JobState.COMPLETED,
    JobState.COMPLETED,
    JobState.COMPLETED,
    JobState.FAILED,
    JobState.CANCELLED,
    JobState.TIMEOUT,
    JobState.OUT_OF_MEMORY,
    JobState.NODE_FAIL,
    JobState.BOOT_FAIL,
    JobState.DEADLINE,
    JobState.PREEMPTED,
]

_PARTITIONS = ["normal", "largemem", "hugemem", "gpu", "devel"]

# time_limit is stored in seconds, ranging from 30 minutes up to 4 weeks
_TIME_LIMITS = [
    30 * 60,
    60 * 60,
    2 * 60 * 60,
    4 * 60 * 60,
    8 * 60 * 60,
    12 * 60 * 60,
    24 * 60 * 60,
    2 * 24 * 60 * 60,
    3 * 24 * 60 * 60,
    7 * 24 * 60 * 60,
    14 * 24 * 60 * 60,
    21 * 24 * 60 * 60,
    28 * 24 * 60 * 60,
]


def _mock_users(abbreviation: str) -> list[str]:
    return [f"{abbreviation}{n:02d}" for n in range(1, random.randint(2, 4))]


def _mock_job(
    job_id: int,
    project_oid: str,
    compute_project_id: str,
    cluster_id: str,
    user: str,
    state: JobState,
    start: datetime,
    end: datetime,
    group_id: int | None = None,
    group_index: int | None = None,
) -> Job:
    submitted = start + timedelta(
        seconds=random.randint(0, max(1, int((end - start).total_seconds())))
    )

    time_limit = random.choice(_TIME_LIMITS)
    job_start = None
    job_end = None
    reason = None
    nodes: list[str] = []

    if state == JobState.PENDING:
        reason = random.choice(
            ["Resources", "Priority", "Dependency", "QOSMaxJobsPerUserLimit"]
        )
    else:
        job_start = submitted + timedelta(minutes=random.randint(1, 60))
        nodes = [
            f"{cluster_id}n{random.randint(1, 400):04d}"
            for _ in range(random.randint(1, 4))
        ]
        if state not in (JobState.RUNNING, JobState.SUSPENDED):
            # a job that hit TIMEOUT ran for its full time limit, others
            # finished (or were killed) sometime within that limit
            runtime = (
                time_limit
                if state == JobState.TIMEOUT
                else random.randint(60, time_limit)
            )
            job_end = min(job_start + timedelta(seconds=runtime), end)

    return Job(
        job_id=job_id,
        group_id=group_id,
        group_index=group_index,
        job_name=f"{random.choice(_JOB_NAME_POOL)}_{job_id}",
        project_oid=project_oid,
        compute_project_id=compute_project_id,
        cluster_id=cluster_id,
        partition=random.choice(_PARTITIONS),
        nodes=nodes,
        working_directory=f"/scratch/{compute_project_id.lower()}/{user}",
        submitted=submitted,
        start=job_start,
        end=job_end,
        time_limit=time_limit,
        user=user,
        state=state,
        reason=reason,
    )


def mock_jobs(
    db_manager: DatabaseManager,
    project_oid: str,
    compute_project_id: str,
    abbreviation: str,
    cluster_ids: set[str],
    start: datetime,
    end: datetime,
    guaranteed_user: str | None = None,
    usernames: list[str] | None = None,
) -> None:
    """
    Creates single jobs in various states as well as a couple of group jobs
    for a compute project on each cluster it uses.

    :param guaranteed_user: If given, this user is deterministically assigned
        to one single job and one group job on each cluster, in addition to
        the regular randomly generated users.
    :type guaranteed_user: str | None

    :param usernames: Existing person usernames that jobs can be assigned to.
    Synthetic usernames are used when this is not provided.
    :type usernames: list[str] | None
    """
    if start >= end:
        return

    users = usernames or _mock_users(abbreviation)
    job_id = random.randint(1_000_000, 8_000_000)
    group_id = random.randint(10_000_000, 18_000_000)

    for cluster_id in cluster_ids:
        for job_index in range(random.randint(3, 8)):
            job_id += random.randint(1, 5)
            state = random.choice(
                [JobState.PENDING, JobState.RUNNING] + _FINISHED_STATES
            )
            user = (
                guaranteed_user
                if guaranteed_user is not None and job_index == 0
                else random.choice(users)
            )
            db_manager.add_item(
                _mock_job(
                    job_id,
                    project_oid,
                    compute_project_id,
                    cluster_id,
                    user,
                    state,
                    start,
                    end,
                )
            )

        for group_index_outer in range(random.randint(1, 2)):
            group_id += random.randint(1, 5)
            group_user = (
                guaranteed_user
                if guaranteed_user is not None and group_index_outer == 0
                else random.choice(users)
            )
            group_state_pool = [JobState.PENDING, JobState.RUNNING] + _FINISHED_STATES
            for group_index in range(random.randint(2, 20)):
                job_id += 1
                db_manager.add_item(
                    _mock_job(
                        job_id,
                        project_oid,
                        compute_project_id,
                        cluster_id,
                        group_user,
                        random.choice(group_state_pool),
                        start,
                        end,
                        group_id=group_id,
                        group_index=group_index,
                    )
                )
