# Security Policy

## debugx's security model

debugx is a diagnostic tool that reads sensitive information (environment variables, source trees, process
lists) by design, in order to put it in a report *for you*. That makes its security posture unusually
important, and the following guarantees are treated as hard invariants, not best-effort behaviour:

1. **debugx never uploads data anywhere.** There is no telemetry, no analytics, no phone-home. The only
   network activity performed by the (optional, on-by-default) network collector is a bare TCP handshake or
   DNS lookup used purely to report reachability -- no payload is ever sent, and the result is only ever
   written back into your own local report.
2. **debugx never executes arbitrary shell commands.** Subprocess calls (`git`) always use a fixed,
   hard-coded argument list -- never `shell=True`, never a string built from user or environment input.
3. **debugx never requires administrator/root privileges.** Collectors that would need elevated access
   (e.g. reading other users' processes) degrade gracefully to what's available.
4. **Secrets are masked by default everywhere.** `mask_secrets=True` is the default for `capture()` and the
   CLI. Passwords, tokens, API keys (AWS/Google/OpenAI/Anthropic/Gemini/GitHub/Slack), JWTs, bearer tokens,
   private key blocks, and connection strings are detected by key name and by value pattern, recursively,
   across dicts, lists, dataclasses, and arbitrary objects. See `debugx/utils/masking.py`.
5. **Kubernetes service account tokens are never read**, only their presence is noted -- the file itself is
   a credential.

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities. Instead, email the maintainers
listed in the repository's GitHub Security Advisories page, or use GitHub's "Report a vulnerability" button
under the Security tab. Include:

- A description of the vulnerability and its impact.
- Steps to reproduce (a minimal repro is very helpful).
- Any suggested fix, if you have one.

We aim to acknowledge reports within 5 business days and to ship a fix or mitigation for confirmed issues
promptly, coordinating disclosure timing with the reporter.

## Scope

In scope: anything in the `debugx` package that could leak data it shouldn't, execute code it shouldn't, or
require privileges it shouldn't need. Out of scope: vulnerabilities in third-party dependencies (please
report those upstream) and issues requiring an already-compromised machine.

## Supported versions

Security fixes are released for the latest minor version on PyPI. Please upgrade before reporting an issue
that may already be fixed.
