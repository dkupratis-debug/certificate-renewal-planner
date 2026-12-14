# Security and data handling

## Scope

This planner compares dates and owner flags from an inventory. It does not open certificate or key files, connect to a service, renew anything or verify a trust chain. Use the current main branch. This demonstration processes a local snapshot with Python’s standard library. It makes no network requests, calls no shell commands and requires no credentials. It cannot verify the accuracy or completeness of its input.

## Protect your data

- Start with the fictional sample. Keep local inventories and generated output outside this repository. Ignore patterns are a convenience and can be overridden.
- Use only the documented fields. Never submit production records, passwords, keys, tokens, customer data or internal identifiers. Use a separate, access-controlled mapping for aliases.
- Treat the report as sensitive. Counts, dates and record positions can reveal information when combined with another dataset. Avoid shared terminals or public CI logs for real reviews.
- Run the code in a nonprivileged local account against a regular file you control. File permissions, symlinks, redirects, backups and terminal history remain the operator’s responsibility.

## Report a security issue

Use [private vulnerability reporting](https://github.com/dkupratis-debug/certificate-renewal-planner/security/advisories/new) when available. Otherwise [contact David privately](https://www.linkedin.com/in/davidkupratis) to arrange a reporting channel. Start with the affected commit, expected behavior and a minimal fictional example. Keep sensitive details out of public issues, pull requests and screenshots.

## Development

CI runs tests with read-only repository permissions, pinned actions and no persisted checkout credentials. Use synthetic fixtures only. Review the staged diff before publishing, including filenames and example data.
