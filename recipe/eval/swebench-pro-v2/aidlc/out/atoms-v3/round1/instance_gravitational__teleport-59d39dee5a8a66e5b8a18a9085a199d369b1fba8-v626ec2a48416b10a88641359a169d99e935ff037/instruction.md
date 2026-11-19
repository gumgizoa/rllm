You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[R2] How should the configuration validation check for a database definition handle a Cloud SQL database that specifies a GCP project ID and an instance ID but no explicit CA certificate, and why?

[D1] On the database server configuration struct, what is the exact name of the field that holds the certificate downloader? What is its type, and is it required or optional?

[D2] What interface should be defined for components that obtain a cloud-hosted database instance's root CA certificate? Please give its exact name, the file it lives in, and its method or methods with full Go signatures. What does each method return?

[D3] What constructor should return the default (real) downloader implementation? Please give its exact function name, full signature including parameter name and type, return type, and the file it is defined in.

[D4] Where should the CA initialization and certificate retrieval logic be implemented? Which type should the methods be on, what are their exact names, and how is the work divided between them?

[F3] How does the CA initialization logic decide whether to obtain a certificate for a given database server? Which accessor does it use to determine the server's kind, and for which exact database types does it fetch a certificate? What does it do for self-hosted servers and any other types, and through which helper and configuration component is the certificate obtained?

[F4] Before assigning an obtained certificate to the server, what validation must the CA initialization perform on the bytes? Which method is used to assign the certificate? What must happen on validation failure, including what the error must contain and whether anything is assigned?

[F5] How is the on-disk cache path for a database instance's CA certificate determined? Under which directory is it stored, and how is the filename chosen for RDS, for Redshift, and for Cloud SQL instances?

[F7] When no cached certificate file exists, how does the retrieval logic obtain the certificate? Which component is responsible for persisting it to disk, where is it written, and with what file permissions? What is returned afterwards?

[F8] How should the download method of the default downloader implementation decide which retrieval logic to use for a given database server, and which server types does it route? What exactly should it return for unsupported types, including self-hosted databases?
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

Give one entry for every question id: R2, D1, D2, D3, D4, F3, F4, F5, F7, F8.
