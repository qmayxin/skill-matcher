# Security Policy

## Supported versions

Until the first stable release, security fixes target the latest commit on `main` and the latest published preview release.

## Reporting a vulnerability

Do not open a public issue for a vulnerability, leaked credential, private repository exposure, unsafe installation path, or command-injection finding.

Use [GitHub private vulnerability reporting](https://github.com/qmayxin/skill-matcher/security/advisories/new). Include:

- affected version or commit;
- reproduction steps;
- expected and observed behavior;
- credential, filesystem, network, or installation impact;
- a suggested fix, if available.

Never include a working token. Revoke or rotate any credential that may have been exposed.

## Security model

- External skills are untrusted code until inspected.
- Credential files are opt-in and parsed without shell execution.
- Tokens must not appear in command arguments, URLs, logs, reports, examples, or tests.
- Public repository search is the default; private visibility requires explicit user intent.
- Installation and migration require an explicit target host and scope.
- Paid calls, publishing, account writes, and destructive operations are outside default authority.
