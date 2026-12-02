# Title Allow `tsh` to Select a Kubernetes Cluster via an Environment Variable

## Description
`tsh` cannot currently select a default Kubernetes cluster through an environment variable. Users who regularly work with a specific cluster must select it manually after logging in.
`tsh` should support configuring the Kubernetes cluster through an environment variable, consistent with how it already reads other Teleport settings from the environment. This should allow users, including contractors or representatives assigned to a specific cluster, to select it automatically.

## Requirements

- A Kubernetes cluster specified through the CLI must take precedence over the Kubernetes cluster environment variable.
