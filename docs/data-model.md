# Data model and contributor workflow

| File | What belongs there |
| --- | --- |
| `record.json` | Shared organization fields: identity, description, website, location, focus areas and recruiting routes |
| `nonprofit.json` | Only the nonprofit extension: public-benefit mission, who it serves, programs, and registration facts when verified |
| `README.md` | Generated page showing both. Never a second editing source |
| `sources/registry.json` | Source URLs, titles, check dates and reuse notes. Each fact points to a registered ID and a precise locator |

## Identity and evidence

The base and extension share the stable organization ID. The renderer rejects overlaps, mismatched IDs and unregistered sources; an extension cannot overwrite the base. A consumer can run `python3 scripts/build.py --show massrobotics` to obtain the merged JSON without another committed copy.

An organization’s self-description as a nonprofit does not establish a specific tax exemption. A shared resident-job page is not an employer’s official hiring route. A location is not a legal employer or an advertised worksite by itself. Unknown values remain missing rather than invented.

## Add a profile

1. Copy the [templates](../templates/organization/) into the appropriate organization category and use the same lower-kebab-case ID in both JSON files.
2. Add evidence to the registry, write the claims once, and regenerate the page. A nonprofit extension may omit all unverified optional fields.
3. Run the check and tests before committing. Private source verification is not permission to publish.

Wikipedia can seed a profile when an article has relevant coverage. Preserve its pinned revision URL and section or infobox locator. Add better or additional evidence from official sources, O*NET or the Work Lexicon later without treating a title match as confirmation. Do not silently replace conflicting source observations; keep and review their provenance before selecting a serving view.

Reference families use typed fields in the [reference record schema](../schemas/reference-record.schema.json); see [all paired examples](examples.md). Put taxonomy and version on occupation records, not roles. A role with more than one supported parent gets one canonical directory and links to the other occupations. An unverified parent stays unresolved. Degrees are award types; programs are institution-specific offerings; certificates, certifications and licenses have distinct meanings.
