# Security Policy

The security of Sunreach Backend and its users is a priority.

If you discover a potential security vulnerability, please report it responsibly by following the guidelines below. We appreciate responsible disclosure and will make every reasonable effort to investigate and address valid security reports in a timely manner.

## Supported Versions

Sunreach Backend is currently under active development.

Only the latest version available on the `main` branch is supported.

Older commits, forks, and unofficial builds are not supported.

## Reporting a Vulnerability

If you believe you have discovered a security vulnerability, please report it
privately through the repository's **Security** tab using **Report a
vulnerability**. This GitHub feature must be enabled in the repository's
security settings by its maintainers; enable it before announcing the
repository publicly. Do not disclose a vulnerability in a public issue,
discussion, or pull request before it has been reviewed.

If GitHub's private vulnerability reporting form is unavailable, contact
[GitHub Support](https://support.github.com/contact) rather than posting
details publicly. This project does not use a personal or Sunreach-specific
email address for security reports.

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

1. Acknowledge receipt of the report.
2. Investigate the issue.
3. Determine its impact.
4. Prepare a fix if necessary.
5. Credit the reporter when appropriate, unless they prefer to remain anonymous.

## Security Best Practices

When contributing to Sunreach Backend:

- Never commit secrets, passwords, API keys, private keys, or authentication tokens.
- Never commit real personal or sensitive user data.
- Store configuration and credentials using environment variables.
- Validate and sanitize all external input.
- Apply authentication and authorization checks consistently.
- Follow the principle of least privilege when introducing permissions or roles.
- Never expose sensitive information, stack traces, or internal implementation details through API responses.
- Prefer secure defaults when designing new API endpoints and configuration options.
- Keep third-party dependencies up to date whenever possible.
- Protect database operations against unauthorized access and unintended data exposure.
- Report security concerns responsibly.
  
## Scope

This policy applies to the Sunreach Backend repository and its source code, documentation, configuration files, and development resources.

Third-party services, dependencies, and external infrastructure are subject to their own security policies.
  