"""Work out a pod's status in one place so every page agrees on it."""

from typing import Any


HEALTHY_STATUSES = frozenset({"Running", "Succeeded"})

# Reasons that only mean "still starting". They must not hide a real failure
# in another container of the same pod.
STARTING_REASONS = frozenset({"ContainerCreating", "PodInitializing"})


def is_healthy(status: str) -> bool:
    return status in HEALTHY_STATUSES


def _container_problem(container: Any) -> str | None:
    """Return why a container is not working, or None if it is fine."""
    state = container.state
    if state is None:
        return None

    if state.waiting:
        reason = state.waiting.reason or "Waiting"
        previous = (
            container.last_state.terminated
            if container.last_state
            else None
        )

        # Between restarts Kubernetes reports only CrashLoopBackOff. The
        # memory kill that caused it is recorded in the previous state.
        if (
            reason == "CrashLoopBackOff"
            and previous
            and previous.reason == "OOMKilled"
        ):
            return "OOMKilled"

        return reason

    # Exit code 0 is a normal finish, such as a completed init container.
    if state.terminated and state.terminated.exit_code != 0:
        return state.terminated.reason or "Error"

    return None


def get_pod_status(pod: Any) -> str:
    phase = pod.status.phase or "Unknown"

    if phase == "Succeeded":
        return phase

    containers = [
        *(pod.status.init_container_statuses or []),
        *(pod.status.container_statuses or []),
    ]
    problems = [
        problem
        for problem in map(_container_problem, containers)
        if problem
    ]

    for problem in problems:
        if problem not in STARTING_REASONS:
            return problem

    if problems:
        return problems[0]

    # Evicted pods can have no container statuses, only a pod-level reason.
    if phase == "Failed":
        return pod.status.reason or phase

    return phase
