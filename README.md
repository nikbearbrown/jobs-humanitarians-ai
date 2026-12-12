# Humanitarians AI Jobs Map Data

Private reference data and generated profiles for the [Humanitarians Jobs MCP server](https://github.com/nikbearbrown/humanitarians-jobs-mcp). The server code and API contract stay in that repo.

**Start with [MassRobotics](organizations/nonprofits/massrobotics/README.md)**, a nonprofit with a core organization record and an extension. [Boston Dynamics](organizations/companies/boston-dynamics/README.md) demonstrates a company needing just the core record.

| Family | Repository location |
| --- | --- |
| Organizations | [organizations/](organizations/) → companies, nonprofits, labs, universities, government agencies, research institutes |
| Occupations and roles | [occupations/](occupations/) → a role lives under its supported occupation; [unresolved roles](occupations/unresolved/roles/) have no assigned parent |
| Capabilities | [skills](skills/), [knowledge](knowledge/), [abilities](abilities/), [technologies](technologies/) |
| Education and qualifications | [degrees](degrees/), [degree-programs](degree-programs/), [certificates](certificates/), [certifications](certifications/), [licenses](licenses/), [courses](courses/) |
| Experience types | [experience-types](experience-types/) describes experience, not anybody's personal history |
| Evidence and checks | [sources](sources/), [schemas](schemas/), [manifests](manifests/) |

The first batch implements organization profiles. Other families are reserved directories, not populated data. No live jobs, private résumés, or raw encyclopedia dumps are committed.

## Build and check

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/build.py --check
python3 -m unittest discover -s tests
```

See the [data model](docs/data-model.md) and [copyable organization templates](templates/organization/).
