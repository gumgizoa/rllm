You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Automatically obtain the root CA certificate for cloud-hosted database instances when not explicitly provided


## Description
Cloud SQL databases cannot be used without manually downloading the instance root CA certificate. The database configuration check rejects a Cloud SQL database that has a project ID and an instance ID but no CA certificate, and the database service never obtains that certificate on its own. RDS and Redshift root certificates are fetched automatically, but the fetching is hard-wired inside the database service, so the way a certificate is obtained cannot be substituted. This adds friction to onboarding and increases the number of configuration knobs users have to manage.

## Requirements
- When the configuration check runs on a Cloud SQL database that has both a GCP project ID and an instance ID but no CA certificate, the check must accept the database as valid.

- When a database server of type RDS, Redshift or Cloud SQL has no CA certificate configured, `initCACert` must assign to that server the certificate obtained through the configured downloader.

- When a database server already has a CA certificate configured, `initCACert` must leave that certificate unchanged.

- When a database server is of any type other than RDS, Redshift or Cloud SQL, including a self-hosted database, `initCACert` must leave its CA certificate unset.

- When the configured downloader returns a certificate, the database service itself, whichever downloader is configured, must store those bytes in a file inside its configured data directory with owner-only file permissions.

- When that stored certificate file already exists for a database instance, `initCACert` must assign the certificate read from the file and must not invoke the configured downloader again.

- When the obtained bytes do not parse as a PEM-encoded X.509 certificate, `initCACert` must return an error whose message contains the database server's name and must not assign a CA certificate to the server.

- When the default downloader is asked to download a certificate for a database type it does not support, including a self-hosted database, it must return a non-nil error and nil certificate bytes.

- The `initCACert` method on the database `Server` should assign a server's CA certificate only when one is not already set on that server. When a CA certificate is already present (`GetCA()` returns a non-empty value), it should leave the server unchanged and return without error and without invoking any download.

- The `initCACert` method should attempt to obtain a certificate only for cloud-hosted database types. It should dispatch on the server's type via `GetType()` and, for `types.DatabaseTypeRDS`, `types.DatabaseTypeRedshift`, and `types.DatabaseTypeCloudSQL`, obtain the certificate via `getCACert`. For self-hosted servers, or any other type that does not support automatic CA download, it should return without obtaining or setting a certificate, leaving the server's CA unchanged.

- When a certificate must be obtained, `initCACert` should retrieve it via `getCACert`, validate that the retrieved bytes parse as a valid X.509 PEM certificate before assignment, and assign it on the server via `SetCA` only after successful validation. If validation fails it should return a wrapped, descriptive error that identifies the server and not assign the certificate.

- The `getCACert` method should determine an on-disk path (under the configured data directory) for the database instance's cached certificate, distinguishing per-instance certificates where appropriate: RDS and Redshift share a common well-known certificate file, while each Cloud SQL instance should be cached under a filename derived from the database server's name. If a cached file already exists at that path, it should read and return the file's contents without invoking any download.

- When no cached certificate file exists, `getCACert` should obtain the certificate through the configured downloader, persist the returned bytes to the computed on-disk path using owner-only file permissions, and return those bytes.

- As a result of the on-disk caching, the downloader should be invoked at most once per database instance: after a certificate has been fetched and written to disk, a subsequent `initCACert` for the same instance must read the cached file rather than invoking the downloader again.

- A default downloader implementation (constructed with the data directory) should inspect the database server's type via `GetType()` and route RDS, Redshift, and Cloud SQL servers to the appropriate retrieval logic, returning a clear error for any unsupported database type. RDS and Redshift retrieval should download from their existing well-known (region-aware for RDS) certificate URLs, and Cloud SQL retrieval should obtain the instance's root certificate from the GCP SQL Admin API, returning a descriptive, actionable error (for example, advising that the service's GCP IAM role needs the `cloudsql.instances.get` permission, or that the certificate can be configured manually) when the certificate is missing or the API request fails.

- When the downloader is left unset in the database server configuration during configuration defaulting (`CheckAndSetDefaults`), it should be populated with a real downloader implementation constructed for the configured data directory.

- The configuration check for a `Database` should no longer require a Cloud SQL instance root certificate to be supplied: a Cloud SQL database that specifies both a project ID and an instance ID but no explicit CA certificate must be considered valid, since the certificate is obtained automatically at runtime.
</change_description>

<questions>
[D1] On the database server configuration struct, what is the exact name of the field that holds the certificate downloader? What is its type, and is it required or optional?

[D2] What interface should be defined for components that obtain a cloud-hosted database instance's root CA certificate? Please give its exact name, the file it lives in, and its method or methods with full Go signatures. What does each method return?

[D3] What constructor should return the default (real) downloader implementation? Please give its exact function name, full signature including parameter name and type, return type, and the file it is defined in.
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: D1, D2, D3.
