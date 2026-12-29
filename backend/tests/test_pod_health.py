import pytest
from kubernetes import client as k8s

import app as app_module
import kubernetes_client
from ai import analyze_pod
from pod_status import get_pod_status


def waiting(reason):
    return k8s.V1ContainerState(
        waiting=k8s.V1ContainerStateWaiting(reason=reason)
    )


def terminated(reason, exit_code):
    return k8s.V1ContainerState(
        terminated=k8s.V1ContainerStateTerminated(
            reason=reason, exit_code=exit_code
        )
    )


RUNNING = k8s.V1ContainerState(running=k8s.V1ContainerStateRunning())


def container(state, previous=None):
    return k8s.V1ContainerStatus(
        name="c", image="i", image_id="", ready=False, restart_count=0,
        state=state, last_state=previous,
    )


def crash_loop(previous_reason):
    return container(
        waiting("CrashLoopBackOff"), terminated(previous_reason, 137)
    )


def pod(phase, containers=None, init=None, name="api", namespace="prod", reason=None):
    return k8s.V1Pod(
        metadata=k8s.V1ObjectMeta(name=name, namespace=namespace),
        status=k8s.V1PodStatus(
            phase=phase, reason=reason,
            container_statuses=containers, init_container_statuses=init,
        ),
    )


@pytest.mark.parametrize(
    ("current", "expected"),
    [
        (pod("Running", [container(RUNNING)]), "Running"),
        (pod("Succeeded", [container(terminated("Completed", 0))]), "Succeeded"),
        (pod("Running", [crash_loop("OOMKilled")]), "OOMKilled"),
        (pod("Running", [crash_loop("Error")]), "CrashLoopBackOff"),
        (pod("Running", [container(terminated("OOMKilled", 137))]), "OOMKilled"),
        (pod("Failed", [container(terminated("Error", 1))]), "Error"),
        (pod("Failed", reason="Evicted"), "Evicted"),
        (pod("Pending"), "Pending"),
        # A failing sidecar must not be hidden by a healthy first container.
        (pod("Running", [container(RUNNING), crash_loop("Error")]), "CrashLoopBackOff"),
        # A finished init container is normal.
        (pod("Running", [container(RUNNING)], [container(terminated("Completed", 0))]), "Running"),
        # A failing init container is the cause, not the container waiting on it.
        (
            pod("Pending", [container(waiting("PodInitializing"))], [crash_loop("Error")]),
            "CrashLoopBackOff",
        ),
        (pod("Pending", [container(waiting("ContainerCreating"))]), "ContainerCreating"),
    ],
)
def test_pod_status(current, expected):
    assert get_pod_status(current) == expected


class FakeCore:
    def __init__(self, pods):
        self.pods = pods

    def list_pod_for_all_namespaces(self):
        return k8s.V1PodList(items=self.pods)

    def list_namespaced_pod(self, namespace):
        return k8s.V1PodList(
            items=[p for p in self.pods if p.metadata.namespace == namespace]
        )

    def read_namespace(self, name):
        return k8s.V1Namespace(
            metadata=k8s.V1ObjectMeta(name=name),
            status=k8s.V1NamespaceStatus(phase="Active"),
        )

    def _empty(self, namespace):
        return k8s.V1ServiceList(items=[])

    list_namespaced_service = _empty
    list_namespaced_config_map = _empty
    list_namespaced_secret = _empty


class FakeApps:
    def list_namespaced_deployment(self, namespace):
        return k8s.V1DeploymentList(items=[])


@pytest.fixture
def cluster(monkeypatch):
    def use(*pods):
        monkeypatch.setattr(kubernetes_client, "v1", FakeCore(list(pods)))
        monkeypatch.setattr(kubernetes_client, "apps_v1", FakeApps())
        for name in (
            "list_all_deployments", "list_nodes",
            "list_namespaces", "list_recent_events",
        ):
            monkeypatch.setattr(app_module, name, lambda: [])
        monkeypatch.setattr(app_module, "get_pod_events", lambda *_: [])
        monkeypatch.setattr(app_module, "get_pod_logs", lambda *_: {"logs": ""})

    return use


def finished_job(number):
    return pod(
        "Succeeded", [container(terminated("Completed", 0))],
        name=f"backup-{number}", namespace="ops",
    )


def test_completed_jobs_do_not_lower_cluster_health(cluster):
    cluster(*(finished_job(number) for number in range(4)))

    summary = app_module.cluster_summary()

    assert summary["health_score"] == 100
    assert summary["incidents"] == []
    assert summary["pods"] == {
        "total": 4, "running": 0, "completed": 4, "failed": 0,
    }
    assert app_module.risks()["risk_count"] == 0


def test_failures_outside_default_namespace_are_reported(cluster):
    cluster(pod("Running", [crash_loop("OOMKilled")]))

    risks = app_module.risks()

    assert risks["risk_count"] == 1
    assert risks["risks"][0]["namespace"] == "prod"
    assert risks["risks"][0]["root_cause"] == "Container exceeded its memory limit."
    assert app_module.analysis()["issue_count"] == 1
    assert app_module.dashboard()["active_risks"] == 1


def test_namespace_counts_crash_loops_but_not_completed_jobs(cluster):
    cluster(
        pod("Running", [crash_loop("Error")], namespace="ops"),
        finished_job(1),
        finished_job(2),
    )

    assert kubernetes_client.get_namespace_details("ops")["unhealthy_pods"] == 1


@pytest.mark.parametrize("status", ["Error", "Evicted", "Pending"])
def test_unrecognised_failures_are_not_reported_as_healthy(status):
    result = analyze_pod({"status": status})

    assert result["severity"] == "Medium"
    assert status in result["root_cause"]
