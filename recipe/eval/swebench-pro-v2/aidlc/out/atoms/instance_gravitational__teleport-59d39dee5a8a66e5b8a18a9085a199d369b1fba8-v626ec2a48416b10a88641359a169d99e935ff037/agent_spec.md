# Title: Automatically obtain the root CA certificate for cloud-hosted database instances when not explicitly provided


## Description
Cloud SQL databases cannot be used without manually downloading the instance root CA certificate. The database service never obtains that certificate on its own. RDS and Redshift root certificates are fetched automatically, but the fetching is hard-wired inside the database service, so the way a certificate is obtained cannot be substituted. This adds friction to onboarding and increases the number of configuration knobs users have to manage.

## Requirements
- The database server `Config` must expose an exported field named `CADownloader` whose type is the `CADownloader` interface.

- When a database server already has a CA certificate configured, the CA initialization logic must leave that certificate unchanged.

- When a stored certificate file already exists for a database instance, the CA initialization logic must assign the certificate read from the file and must not invoke the configured `CADownloader` again.

- When the obtained bytes do not parse as a PEM-encoded X.509 certificate, the CA initialization logic must return an error whose message contains the database server's name and must not assign a CA certificate to the server.

- The CA initialization logic should assign a server's CA certificate only when one is not already set on that server. When a CA certificate is already present (`GetCA()` returns a non-empty value), it should leave the server unchanged and return without error and without invoking any download.

- When a certificate must be obtained, the CA initialization logic should retrieve it, validate that the retrieved bytes parse as a valid X.509 PEM certificate before assignment, and assign it on the server via `SetCA` only after successful validation. If validation fails it should return a wrapped, descriptive error that identifies the server and not assign the certificate.

- The certificate retrieval logic should determine an on-disk path (under the configured data directory) for the database instance's cached certificate, distinguishing per-instance certificates where appropriate: RDS and Redshift share a common well-known certificate file, while each Cloud SQL instance should be cached under a filename derived from the database server's name. If a cached file already exists at that path, it should read and return the file's contents without invoking any download.

- As a result of the on-disk caching, the downloader should be invoked at most once per database instance: after a certificate has been fetched and written to disk, a subsequent CA initialization for the same instance must read the cached file rather than invoking the downloader again.

- A `CADownloader` interface should be defined whose single `Download` method accepts a context and a database server and returns the CA certificate bytes along with any error encountered during retrieval.

- For the default downloader, RDS and Redshift retrieval should download from their existing well-known (region-aware for RDS) certificate URLs, and Cloud SQL retrieval should obtain the instance's root certificate from the GCP SQL Admin API, returning a descriptive, actionable error (for example, advising that the service's GCP IAM role needs the `cloudsql.instances.get` permission, or that the certificate can be configured manually) when the certificate is missing or the API request fails.

- The database server `Config` should expose an optional exported `CADownloader` field of type `CADownloader`. When this field is left unset during configuration defaulting (`CheckAndSetDefaults`), it should be populated with a real downloader implementation for the configured data directory.

## New Interfaces
- Path: `lib/srv/db/ca.go`

- Name: `CADownloader`

- Type: interface

- Input: NA

- Output: NA

- Description: Public interface for components that obtain the root CA certificate of a cloud-hosted database instance. It declares a single method, `Download`, which takes a `context.Context` and a database server and returns the certificate bytes together with an `error`.

- Type: struct

- Input: None

- Output: None

- Description: Interface for cloud database CA certificate downloaders, declaring a `Download` method that takes a `context.Context` and a database server and returns `([]byte, error)`, the CA certificate bytes for a database instance.
