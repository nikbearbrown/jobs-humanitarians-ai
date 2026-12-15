# Startup screening policy

A startup for this dataset is an **independent, privately held operating company founded within the past five years**. Bootstrapped companies qualify. Public companies, subsidiaries, holding vehicles and non-operating funds do not. If we cannot verify a required fact, the status is unknown.

## Funding signal for prioritizing job leads

| Recent amount confirmed sold or raised | Report as |
| --- | --- |
| $500,000 or more | Strong funding signal; check the careers site |
| $250,000 to $499,999 | Watch band |
| Below $250,000 | Below the screening thresholds on this evidence |
| No comparable evidence | Unknown; not zero |

Use a 36-month window and no maximum funding amount. For Form D, use **Total Amount Sold** on the latest linked filing for the offering, not the offering target. Do not add amendments together. The flag is about observed funding, not cash remaining, payroll, or likely employment. A bootstrapped company can hire; a funded company need not be hiring. A current job listing or company hiring announcement is separate evidence.

[Form D](https://www.sec.gov/resources-small-businesses/exempt-offerings/filing-form-d-notice) applies to specified exempt securities offerings. Self-funding or revenue alone does not create a Form D filing obligation. A startup can have funding we cannot observe in Form D.

See the [machine-readable rule](startup-screening-policy.json). This defines the fields for a later enrichment pass; it does not assign company funding statuses from the historical identity snapshot.
