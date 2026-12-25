# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 1.2.x   | Yes       |
| 1.0.x   | No        |

## Reporting a vulnerability

Please don't open a public issue for security problems. Report them privately with
[GitHub's private vulnerability reporting](https://github.com/sreecharan-desu/hack.voltqueue/security/advisories/new).

Include the VoltQueue and Python versions, steps to reproduce, and the impact you see. You should get a reply
within a week, and we'll keep you posted while a fix is prepared.

## Scope

VoltQueue reads local CSV or Excel files, writes under `outputs/`, and can serve a local FastAPI app.
Of particular interest are issues where a crafted path or upload could read or write outside `data/` and
`outputs/`, run unexpected commands, or treat a blank or unknown station status as allocatable.

Local runs do not require production secrets. Do not file reports that depend on unpublished credentials.
