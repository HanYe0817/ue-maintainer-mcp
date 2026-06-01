# Security Policy

`ue-maintainer-mcp` is designed for local maintainer workflows and CI usage. The default posture is read-first.

## Default Protections

- The MCP server uses local stdio transport by default.
- Tools do not accept arbitrary shell strings.
- Unreal command execution is allowlisted.
- Commandlets are dry-run by default.
- Actual Unreal command execution requires `UE_MAINTAINER_ALLOW_COMMANDS=1`.
- Config snapshots redact secret-like keys such as token, password, api key, and secret.

## Reporting Security Issues

Open a private security advisory or contact the maintainers directly once the public repository is created. Do not disclose exploitable issues in public issues before a fix is available.

## Threat Model

Primary risks:

- An AI agent requesting unsafe command execution.
- Logs or config files leaking credentials.
- A malicious repository crafting files that confuse parsers or reports.

Mitigations:

- Keep command execution behind an explicit environment variable.
- Treat project data as untrusted input.
- Prefer structured arguments over shell strings.
- Redact secret-like config entries.
- Avoid network listeners unless explicitly configured by the user.
