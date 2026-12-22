# Certificate Renewal Planner

[![CI](https://github.com/dkupratis-debug/certificate-renewal-planner/actions/workflows/test.yml/badge.svg)](https://github.com/dkupratis-debug/certificate-renewal-planner/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Which renewals need attention today, and who still needs an owner?** This offline tool turns a CSV of expiration dates, lead times and ownership flags into a prioritized worklist. It never connects to a host, opens a certificate, reads a private key or performs a renewal.

[Sample inventory](examples/inventory.csv) · [Decision logic](planner.py) · [Report renderer](report.py) · [Regression tests](test_planner.py) · [Data handling](SECURITY.md)

## Demo

![Terminal recording of planner.py reading examples/inventory.csv at 2026-12-13T12:00:00Z and printing the prioritized renewal worklist](assets/demo.gif)

This recording runs `python planner.py examples/inventory.csv --as-of 2026-12-13T12:00:00Z` against the fictional sample inventory. The planner prints one expired record, two renew-now records, one upcoming window, one later window, and two missing owners, then reports exit code 1 because items need review.

## Try it locally

Use Python 3.10 or newer. The standard library is enough. From the repository directory in PowerShell, run these commands with the fictional inventory.

```powershell
python planner.py examples/inventory.csv --as-of 2026-12-13T12:00:00Z
python planner.py examples/inventory.csv --as-of 2026-12-13T12:00:00Z --format json
python planner.py examples/inventory.csv --as-of 2026-12-13T12:00:00Z --format html | Out-File -Encoding utf8 -FilePath sample-plan.html
python -m unittest discover -v
```

Open `sample-plan.html` locally. It is a self-contained report that can be printed without connecting to another service. The example intentionally returns **exit code 1** from the planner because it contains items to review. The test command should exit with 0.

## Read the sample

Five fictional entries produce this worklist at the specified instant. The CSV header is record 1. Records are ordered by expiry and then by input position.

| Stage | CSV record | Why it appears here |
| --- | --- | --- |
| Expired | 2 | Its inventory date passed on December 12. Verify whether the inventory is current. |
| Renew now | 6 | Its ten-day window opened on December 6. An owner is missing. |
| Renew now | 3 | Its seven-day window opens exactly at the review instant. |
| Next 7 days | 4 | Its thirty-day window opens December 18. An owner is missing. |
| Later | 5 | Its fourteen-day window opens in February. |

**Two entries lack owners.** That count overlaps the time groups. Try moving the review instant back by one second. Record 3 switches to upcoming because the renewal window has yet to open.

## Input contract

Use UTF-8 with this exact header and no additional columns. The input limit is 1 MiB and 10,000 records. Keep local inventories and reports outside the checkout.

```csv
ref,expires_at,lead_days,owner_assigned
C-0001,2026-12-12T06:00:00Z,14,yes
```

- `ref` is a unique alias made of C- and four ASCII digits. Leave out hostnames, contact details and certificate contents.
- `expires_at` and `--as-of` use UTC seconds in YYYY-MM-DDTHH:MM:SSZ format. If omitted, the review time defaults to the current UTC second.
- `lead_days` is a whole number from 1 to 180 without leading zeros. Each day is 24 hours. The project uses calendar days with no business-day or holiday adjustment.
- `owner_assigned` takes yes or no. It records whether someone is responsible and omits their identity.

The renewal window starts at expiry minus the chosen lead time. At or past expiry, the planner flags expired. Before expiry, an open window is due. A window opening within the next seven days, including the exact boundary, is upcoming. All other windows are later. These are conservative planning rules for this demo.

| Exit | Meaning |
| --- | --- |
| 0 | All renewals are still ahead and owners are assigned |
| 1 | At least one entry is due, expired or missing an owner |
| 2 | Invalid input or arguments. No partial report |

## Limits and privacy

The CSV is a snapshot. This report cannot establish whether a certificate has been replaced, is trusted or is deployed on a service. Verify changes against your approved inventory. [NIST SP 1800-16](https://csrc.nist.gov/pubs/sp/1800/16/final) describes the broader certificate management process.

Reports omit aliases and paths. Dates and record positions can still be sensitive. The HTML renderer includes no scripts or remote assets and uses a content security policy that permits only the embedded stylesheet by its hash. See [SECURITY.md](SECURITY.md) for reporting and handling instructions. Licensed under [MIT](LICENSE).
