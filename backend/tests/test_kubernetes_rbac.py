"""Keep infrastructure/rbac.yaml equal to the Kubernetes calls the backend makes."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RBAC = ROOT / "infrastructure" / "rbac.yaml"
CLIENT = ROOT / "backend" / "kubernetes_client.py"

RESOURCES = {
    "pod": ("", "pods"),
    "pod_log": ("", "pods/log"),
    "event": ("", "events"),
    "node": ("", "nodes"),
    "namespace": ("", "namespaces"),
    "service": ("", "services"),
    "config_map": ("", "configmaps"),
    "deployment": ("apps", "deployments"),
}
VERBS = {"read": "get", "list": "list"}


def documents():
    return {item["kind"]: item for item in yaml.safe_load_all(RBAC.read_text())}


def permissions_used():
    calls = re.findall(r"\b(?:apps_)?v1\.([a-z_]+)\(", CLIENT.read_text())
    used = set()

    for call in calls:
        verb, _, resource = call.partition("_")
        resource = resource.removeprefix("namespaced_").removesuffix("_for_all_namespaces")
        # An unknown resource or a write call fails here, so it has to be reviewed.
        used.add((*RESOURCES[resource], VERBS[verb]))

    return used


def permissions_granted():
    return {
        (group, resource, verb)
        for rule in documents()["ClusterRole"]["rules"]
        for group in rule["apiGroups"]
        for resource in rule["resources"]
        for verb in rule["verbs"]
    }


def test_role_grants_exactly_what_the_backend_calls():
    assert permissions_granted() == permissions_used()


def test_role_is_read_only_and_cannot_see_secrets():
    for _, resource, verb in permissions_granted():
        assert verb in {"get", "list"}
        assert "secret" not in resource


def test_deployment_uses_the_bound_service_account():
    account = documents()["ServiceAccount"]["metadata"]
    subject = documents()["ClusterRoleBinding"]["subjects"][0]
    deployment = yaml.safe_load(
        (ROOT / "infrastructure" / "backend-deployment.yaml").read_text()
    )

    assert (subject["name"], subject["namespace"]) == (account["name"], account["namespace"])
    assert deployment["metadata"]["namespace"] == account["namespace"]
    assert deployment["spec"]["template"]["spec"]["serviceAccountName"] == account["name"]
