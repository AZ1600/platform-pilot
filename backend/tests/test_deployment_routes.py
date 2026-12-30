import pytest
from fastapi.testclient import TestClient
from kubernetes import client as k8s
from kubernetes.client.exceptions import ApiException

import app as app_module
import kubernetes_client

HEADERS = {"Authorization": "Bearer viewer-token"}


def deployment(namespace, ready):
    labels = {"app": "web"}
    return k8s.V1Deployment(
        metadata=k8s.V1ObjectMeta(name="web", namespace=namespace),
        spec=k8s.V1DeploymentSpec(
            replicas=3,
            selector=k8s.V1LabelSelector(match_labels=labels),
            template=k8s.V1PodTemplateSpec(),
        ),
        status=k8s.V1DeploymentStatus(ready_replicas=ready, available_replicas=ready),
    )


class FakeApps:
    deployments = {"default": deployment("default", 3), "payments": deployment("payments", 1)}

    def read_namespaced_deployment(self, name, namespace):
        if name != "web" or namespace not in self.deployments:
            raise ApiException(status=404, reason="Not Found")
        return self.deployments[namespace]


class FakeCore:
    def list_namespaced_pod(self, namespace, label_selector):
        return k8s.V1PodList(
            items=[k8s.V1Pod(metadata=k8s.V1ObjectMeta(name=f"{namespace}-web-1"))]
        )


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("PLATFORM_VIEWER_TOKEN", "viewer-token")
    monkeypatch.setattr(kubernetes_client, "apps_v1", FakeApps())
    monkeypatch.setattr(kubernetes_client, "v1", FakeCore())
    return TestClient(app_module.app)


@pytest.mark.parametrize(
    ("namespace", "ready", "severity"),
    [("default", 3, "Low"), ("payments", 1, "High")],
)
def test_same_name_in_two_namespaces_returns_the_requested_one(api, namespace, ready, severity):
    body = api.get(f"/deployments/{namespace}/web", headers=HEADERS).json()

    assert (body["namespace"], body["ready"]) == (namespace, ready)
    assert body["pods"] == [f"{namespace}-web-1"]
    assert body["analysis"]["severity"] == severity


def test_missing_deployment_returns_404(api):
    response = api.get("/deployments/payments/missing", headers=HEADERS)

    assert response.status_code == 404
    assert response.json() == {"detail": "Kubernetes resource not found."}


def test_deployment_details_need_a_token(api):
    assert api.get("/deployments/payments/web").status_code == 401


@pytest.mark.parametrize(
    ("status", "message"),
    [(403, "not allowed"), (500, "request failed")],
)
def test_kubernetes_errors_do_not_leak_the_response(api, monkeypatch, status, message):
    def refuse():
        raise ApiException(status=status, reason="internal-node-name")

    monkeypatch.setattr(app_module, "list_all_deployments", refuse)
    response = api.get("/deployments", headers=HEADERS)

    assert response.status_code == 502
    assert message in response.json()["detail"]
    assert "internal-node-name" not in response.text
