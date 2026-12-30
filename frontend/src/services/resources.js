const segment = encodeURIComponent;

export const podPath = (namespace, name) =>
  `/pods/${segment(namespace)}/${segment(name)}`;

export const deploymentPath = (namespace, name) =>
  `/deployments/${segment(namespace)}/${segment(name)}`;

// Turns the API lists into rows for global search and the command palette.
export function toSearchItems({
  pods = [],
  deployments = [],
  nodes = [],
  namespaces = [],
}) {
  return [
    ...pods.map(({ name, namespace, status }) => ({
      type: "Pod",
      icon: "🟢",
      name,
      namespace,
      status,
      path: podPath(namespace, name),
    })),
    ...deployments.map(({ name, namespace, status }) => ({
      type: "Deployment",
      icon: "📦",
      name,
      namespace,
      status,
      path: deploymentPath(namespace, name),
    })),
    ...nodes.map(({ name, status }) => ({
      type: "Node",
      icon: "🖥️",
      name,
      status,
      path: `/nodes/${segment(name)}`,
    })),
    ...namespaces.map(({ name, status }) => ({
      type: "Namespace",
      icon: "📁",
      name,
      status,
      path: `/namespaces/${segment(name)}`,
    })),
  ];
}
