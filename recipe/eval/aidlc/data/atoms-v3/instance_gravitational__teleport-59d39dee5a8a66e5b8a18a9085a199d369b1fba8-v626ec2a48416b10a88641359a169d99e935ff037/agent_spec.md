# Title: Automatically obtain the root CA certificate for cloud-hosted database instances when not explicitly provided


## Description
Cloud SQL databases cannot be used without manually downloading the instance root CA certificate. The database service never obtains that certificate on its own. RDS and Redshift root certificates are fetched automatically, but the fetching is hard-wired inside the database service, so the way a certificate is obtained cannot be substituted. This adds friction to onboarding and increases the number of configuration knobs users have to manage.

## Requirements
- When a database server of type RDS, Redshift or Cloud SQL has no CA certificate configured, the CA initialization method must assign to that server the certificate obtained through the configured downloader.

- When a database server already has a CA certificate configured, the CA initialization method must leave that certificate unchanged.

- When a database server is of any type other than RDS, Redshift or Cloud SQL, including a self-hosted database, the CA initialization method must leave its CA certificate unset.

- When the configured downloader returns a certificate, the database service itself, whichever downloader is configured, must store those bytes in a file inside its configured data directory with owner-only file permissions.

- When that stored certificate file already exists for a database instance, the CA initialization method must assign the certificate read from the file and must not invoke the configured downloader again.

- When the obtained bytes do not parse as a PEM-encoded X.509 certificate, the CA initialization method must return an error whose message contains the database server's name and must not assign a CA certificate to the server.

- When the default downloader is asked to download a certificate for a database type it does not support, including a self-hosted database, it must return a non-nil error and nil certificate bytes.

- The CA initialization method should assign a server's CA certificate only when one is not already set on that server. When a CA certificate is already present (`GetCA()` returns a non-empty value), it should leave the server unchanged and return without error and without invoking any download.

- The CA initialization method should attempt to obtain a certificate only for cloud-hosted database types. It should dispatch on the server's type via `GetType()` and, for `types.DatabaseTypeRDS`, `types.DatabaseTypeRedshift`, and `types.DatabaseTypeCloudSQL`, obtain the certificate via the CA retrieval method. For self-hosted servers, or any other type that does not support automatic CA download, it should return without obtaining or setting a certificate, leaving the server's CA unchanged.

- When a certificate must be obtained, the CA initialization method should retrieve it via the CA retrieval method, validate that the retrieved bytes parse as a valid X.509 PEM certificate before assignment, and assign it on the server via `SetCA` only after successful validation. If validation fails it should return a wrapped, descriptive error that identifies the server and not assign the certificate.

- The CA retrieval method should determine an on-disk path (under the configured data directory) for the database instance's cached certificate, distinguishing per-instance certificates where appropriate: RDS and Redshift share a common well-known certificate file, while each Cloud SQL instance should be cached under a filename derived from the database server's name. If a cached file already exists at that path, it should read and return the file's contents without invoking any download.

- When no cached certificate file exists, the CA retrieval method should obtain the certificate through the configured downloader, persist the returned bytes to the computed on-disk path using owner-only file permissions, and return those bytes.

- As a result of the on-disk caching, the downloader should be invoked at most once per database instance: after a certificate has been fetched and written to disk, a subsequent CA initialization for the same instance must read the cached file rather than invoking the downloader again.

- A default downloader implementation (constructed with the data directory) should inspect the database server's type via `GetType()` and route RDS, Redshift, and Cloud SQL servers to the appropriate retrieval logic, returning a clear error for any unsupported database type. RDS and Redshift retrieval should download from their existing well-known (region-aware for RDS) certificate URLs, and Cloud SQL retrieval should obtain the instance's root certificate from the GCP SQL Admin API, returning a descriptive, actionable error (for example, advising that the service's GCP IAM role needs the `cloudsql.instances.get` permission, or that the certificate can be configured manually) when the certificate is missing or the API request fails.

- When the downloader is left unset in the database server configuration during configuration defaulting (`CheckAndSetDefaults`), it should be populated with a real downloader implementation constructed for the configured data directory.
