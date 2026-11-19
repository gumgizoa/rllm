# Title: Automatically obtain the root CA certificate for cloud-hosted database instances when not explicitly provided


## Description
Cloud SQL databases cannot be used without manually downloading the instance root CA certificate. The database service never obtains that certificate on its own. RDS and Redshift root certificates are fetched automatically, but the fetching is hard-wired inside the database service, so the way a certificate is obtained cannot be substituted. This adds friction to onboarding and increases the number of configuration knobs users have to manage.

## Requirements
- When a database server already has a CA certificate configured, the CA initialization logic must leave that certificate unchanged.

- When a stored certificate file already exists for a database instance, the CA initialization logic must assign the certificate read from the file and must not invoke the configured downloader again.

- The CA initialization logic of the database server should assign a server's CA certificate only when one is not already set on that server. When a CA certificate is already present (`GetCA()` returns a non-empty value), it should leave the server unchanged and return without error and without invoking any download.

- If a cached certificate file for the database instance already exists on disk, the service should read and return the file's contents without invoking any download.

- As a result of the on-disk caching, the downloader should be invoked at most once per database instance: after a certificate has been fetched and written to disk, a subsequent CA initialization for the same instance must read the cached file rather than invoking the downloader again.

- In the default downloader implementation, RDS and Redshift retrieval should download from their existing well-known (region-aware for RDS) certificate URLs, and Cloud SQL retrieval should obtain the instance's root certificate from the GCP SQL Admin API, returning a descriptive, actionable error (for example, advising that the service's GCP IAM role needs the `cloudsql.instances.get` permission, or that the certificate can be configured manually) when the certificate is missing or the API request fails.

- When the database server configuration's downloader field is left unset during configuration defaulting (`CheckAndSetDefaults`), it should be populated with a real downloader implementation constructed for the configured data directory.
