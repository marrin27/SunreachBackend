# Security Policy

The security of Sunreach and its users is a priority.

If you discover a potential security vulnerability, please report it responsibly by following the guidelines below. We appreciate responsible disclosure and will make every reasonable effort to investigate and address valid security reports in a timely manner.

## Supported Versions

Sunreach is currently in alpha and under active development.

Only the latest version available on the `main` branch is supported.

Older commits, forks, and unofficial builds are not supported.

## Reporting a Vulnerability

If you believe you have discovered a security vulnerability, please report it
privately through the repository's **Security** tab using **Report a
vulnerability**.

Do not disclose a vulnerability in a public issue, discussion, or pull request
before it has been reviewed.

If the private reporting form is unavailable, open a public issue or discussion
titled "Security contact request" **without any technical details** (no
description of the vulnerability, no affected component, no proof of concept).
A maintainer will reply with a private way to continue. This project does not
publish a personal or Sunreach-specific email address for security reports.

## What to Include

Please include:

- A description of the vulnerability.
- Steps to reproduce it.
- The affected component.
- The potential impact.
- Any proof-of-concept, screenshots, or logs that may help us reproduce the issue.

## Responsible Disclosure

Please allow a reasonable amount of time for the vulnerability to be investigated and resolved before making it public.

Coordinated disclosure helps protect users while a fix is being prepared.

## What Happens Next

After receiving your report, the maintainers will:

1. Acknowledge receipt of the report, on a best-effort basis within 7 days.
2. Investigate the issue.
3. Determine its impact.
4. Prepare a fix if necessary.
5. Credit the reporter when appropriate, unless they prefer to remain anonymous.

Sunreach is maintained in spare time and does not offer a bug bounty.

## Security Best Practices

When contributing to Sunreach:

- Never commit secrets, passwords, API keys, or authentication tokens.
- Never commit real personal or sensitive user data.
- Never include real personal information in mock or demonstration data.
- Store configuration using environment variables whenever possible.
- Validate and sanitize user input appropriately.
- Do not introduce dependencies from untrusted sources.
- Keep third-party dependencies up to date whenever possible.
- Do not expose sensitive information through the user interface or browser console.
- Report security concerns responsibly.

## Scope

This policy applies to the Sunreach backend repository and its source code, documentation, configuration files, and development resources

Vulnerabilities in the user interface or browser code belong to the [Sunreach frontend repository](https://github.com/marrin27/SunreachFrontend), which has its own security policy. If you are not sure where an issue belongs, report it in either repository and the maintainers will redirect it.

Third-party services, dependencies, and external infrastructure are subject to their own security policies.
