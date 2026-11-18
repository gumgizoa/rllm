# Title Allow `tsh` to Select a Kubernetes Cluster via an Environment Variable

## Description
`tsh` cannot currently select a default Kubernetes cluster through an environment variable. Users who regularly work with a specific cluster must select it manually after logging in.
`tsh` should support configuring the Kubernetes cluster through an environment variable, consistent with how it already reads other Teleport settings from the environment. This should allow users, including contractors or representatives assigned to a specific cluster, to select it automatically.

## Requirements

- `tsh` must recognize the `TELEPORT_KUBE_CLUSTER` environment variable and assign its value to `KubernetesCluster` when no Kubernetes cluster is specified through the CLI.

- A Kubernetes cluster specified through the CLI must take precedence over `TELEPORT_KUBE_CLUSTER`.

- Path normalization must remove trailing separators; for example, `teleport-data/` must become `teleport-data`.

- Empty or unset environment variables must not overwrite existing CLI values. If no applicable CLI or environment value is provided, `KubernetesCluster`, the cluster name, and the home path must remain empty.
