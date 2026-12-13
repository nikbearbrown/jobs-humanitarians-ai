"""Validate typed reference data and generate the human-readable examples index."""
from pathlib import Path
import os
import re
from build import ROOT, read, validate, check_evidence, md

INDEX = ROOT / "docs/examples.md"
ORG_LABELS = {"company":"Company","nonprofit":"Nonprofit","university":"University","lab":"Lab",
              "government_agency":"Government agency","research_institute":"Research institute"}
TITLES = {"classification":"Occupational classification","descriptor":"O*NET descriptor",
          "mapping_basis":"Basis for this mapping","technology_kind":"Technology type","experience_kind":"Experience type",
          "jurisdiction":"Jurisdiction","award_level":"Award level","program_code":"Catalog program code","course_code":"Catalog subject code",
          "certificate_kind":"Certificate type","issuer_name":"Issuer","regulator_name":"Regulator",
          "credits":"Credit or unit measure","exam_code":"Exam code"}
PREDICATES = {"role_of":"Role within occupation","offered_by":"Offered by","awards":"Leads to degree",
              "includes_course":"Includes course"}

def metadata():
    return read(ROOT / "schemas/reference-families.json")

def collect_references(sources, organizations):
    config = metadata()
    categories = config["families"]
    index = {ident:(folder, "organization", org["display_name"]["value"]) for ident,(folder,org) in organizations.items()}
    found = {}
    classifications = set()
    for top in sorted({x["directory"] for x in categories.values()}):
        for file in sorted((ROOT / top).rglob("record.json")):
            row = read(file)
            validate("reference-record", row)
            check_evidence(row, sources)
            kind, ident = row["record_type"], row["entity_id"]
            parts = file.relative_to(ROOT).parts
            if ident in index or file.parent.name != ident or parts[0] != categories[kind]["directory"]:
                raise ValueError(f"Duplicate identity or wrong directory: {file}")
            if (kind == "role" and (len(parts) != 5 or parts[2] != "roles")) or (kind != "role" and len(parts) != 3):
                raise ValueError(f"Wrong directory depth or missing roles directory: {file}")
            if kind == "occupation":
                c = row["facts"]["classification"]["value"]
                key = (c["taxonomy"], c["release"], c["code"])
                if key in classifications:
                    raise ValueError(f"Duplicate occupation key: {key}")
                classifications.add(key)
            index[ident] = (file.parent, kind, row["display_name"]["value"])
            found[ident] = (file.parent, row)
    for ident,(folder,row) in found.items():
        targets, parent = set(), []
        for edge in row["relations"]:
            tid, pred = edge["target_id"], edge["predicate"]
            rule = config["relationships"][pred]
            if tid not in index or tid == ident or (pred,tid) in targets:
                raise ValueError(f"Duplicate, self, or unmatched reference: {ident}: {pred} {tid}")
            targets.add((pred,tid))
            kind = row["record_type"]
            if kind not in rule["subject_types"] or index[tid][1] not in rule["target_types"]:
                raise ValueError(f"Wrong relationship types: {ident}: {pred} {tid}")
            if pred == "role_of":
                parent.append((tid, edge["review_status"]))
        if row["record_type"] == "role":
            container = folder.parent.parent.name
            if container == "unresolved":
                if parent:
                    raise ValueError(f"Unresolved role must not imply a settled parent: {ident}")
            elif (container, "source_checked") not in parent and (container, "reviewed") not in parent:
                raise ValueError(f"Role placement requires a sourced matching parent: {ident}")
        required = {"degree_program":{"awards","offered_by"},"certificate":{"offered_by"},"course":{"offered_by"}}
        if not required.get(row["record_type"],set()).issubset({x[0] for x in targets}):
            raise ValueError(f"Missing required relationship for {ident}")
    return found,index

def fmt(v):
    if isinstance(v,dict):
        if set(v)=={"value","unit"}:
            return md(str(v["value"])+" "+v["unit"])
        if set(v)=={"taxonomy","code","release"}:
            return md(v["taxonomy"]+" "+v["code"]+" (release "+v["release"]+")")
        if set(v)=={"vocabulary","code","category"}:
            return md(v["vocabulary"]+" "+v["code"]+" ("+v["category"].replace("_"," ")+")")
        raise ValueError(f"Unsupported fact shape: {list(v)}")
    return md(str(v).replace("_"," "))

def render(folder,row,sources,index,found):
    use = {}
    def cite(fact):
        out = []
        for e in fact["evidence"]:
            key=(e["source_id"],e["locator"])
            use.setdefault(key,len(use)+1)
            out.append(f"[^{use[key]}]")
        return (" (candidate)" if fact["review_status"]=="candidate" else "")+" "+"".join(out)
    name=row["display_name"]["value"]
    category=metadata()["families"][row["record_type"]]["label"]
    lines=["<!-- Generated by scripts/build.py. Edit record.json, then rebuild. -->",f"# {md(name)}","",
           f"**{category}** · [JSON record](record.json)"+cite(row["display_name"]),"",
           md(row["description"]["value"])+cite(row["description"]),"","## Key details",""]
    for k,v in row["facts"].items():lines.append(f"- **{TITLES[k]}:** {fmt(v['value'])}"+cite(v))
    if row["relations"]:
        lines.extend(["","## Related entries",""])
        for e in row["relations"]:
            target,_,title=index[e["target_id"]]
            link=os.path.relpath(target/"README.md",folder)
            lines.append(f"- **{PREDICATES[e['predicate']]}:** [{md(title)}]({link})"+cite(e))
    inbound=[(fid,data) for fid,(_,data) in found.items() if any(e["target_id"]==row["entity_id"] and e["predicate"]=="role_of" for e in data["relations"])]
    if inbound:
        lines.extend(["","## Role examples",""])
        for fid,data in sorted(inbound):
            target,_,title=index[fid]
            lines.append(f"- [{md(title)}]({os.path.relpath(target/'README.md',folder)})")
    evidence_file=folder/"onet-evidence.json"
    candidate_file=folder/"candidate-matches.json"
    if evidence_file.is_file():
        evidence=read(evidence_file)
        if evidence["occupation_code"]!=row["facts"]["classification"]["value"]["code"]:
            raise ValueError(f"Wrong occupation evidence: {folder}")
        lines.extend(["","## O*NET 31.0 evidence","",
                      f"- **Reported titles ({len(evidence['reported_titles'])}):** " +
                      (", ".join(md(x[1]) for x in evidence["reported_titles"][:8]) or "None in this release"),
                      f"- **Alternate title observations:** {len(evidence['alternate_titles'])}",
                      f"- **Related occupation links:** {len(evidence['related_occupations'])}",
                      f"- **Skill, knowledge and ability rating rows:** {len(evidence['ratings'])}",
                      f"- **Software example rows:** {len(evidence['software_examples'])}","",
                      "Open the [complete evidence JSON](onet-evidence.json) and [field definitions](../../docs/reference-expansion.md). Titles do not by themselves establish a role’s parent; ratings are occupation-level, not job or individual scores."])
    if candidate_file.is_file():
        candidates=read(candidate_file)
        if candidates["occupation_parent"] is not None:
            raise ValueError(f"Unreviewed role parent: {folder}")
        lines.extend(["","## Occupation candidates",""])
        for c in candidates["occupation_candidates"]:
            target,kind,title=index[c["occupation_id"]]
            if kind!="occupation": raise ValueError(f"Wrong candidate target: {c}")
            link=os.path.relpath(target/"README.md",folder)
            lines.append(f"- [{md(title)}]({link}) ({c['code']}; {md(c['evidence_kind'].replace('_',' '))})")
        if not candidates["occupation_candidates"]:
            lines.append("No occupation candidate identified in this pass.")
        lines.extend(["","[Match evidence JSON](candidate-matches.json). These links are suggestions, not a parent assignment."])
    if row["notes"]:
        lines.extend(["","## Interpretation notes",""]+["- "+md(x) for x in row["notes"]])
    lines.extend(["","## Evidence",""])
    for (s,l),n in use.items():
        meta=sources[s]
        lines.append(f"[^{n}]: [{md(meta['title'])}](<{meta['url']}>), {md(l)}. Checked {meta['checked_on']}.")
    return "\n".join(lines)+"\n"

def render_index(organizations, references):
    examples=[]
    for folder,record in organizations.values():
        examples.append((ORG_LABELS[record["organization_type"]],record["display_name"]["value"],folder,record["organization_type"]=="nonprofit"))
    for folder,record in references.values():
        label=metadata()["families"][record["record_type"]]["label"]
        examples.append((label,record["display_name"]["value"],folder,False))
    order=["Company","Nonprofit","University","Lab","Government agency","Research institute"]+[x["label"] for x in metadata()["families"].values()]
    assert all(x[0] in order for x in examples)
    text=["<!-- Generated by scripts/build.py. -->","# Profile examples: Markdown and JSON","",
          "Open **Markdown** for the human-readable page or **JSON** for the source record. Edit JSON; regenerate Markdown.",
          "A subtype extension adds facts to a record without copying the shared organization fields.","",
          "| Family | Entry | Human page | Machine record |","| --- | --- | --- | --- |"]
    for kind,name,folder,has_ext in sorted(examples,key=lambda x:(order.index(x[0]),x[1])):
        rel=os.path.relpath(folder,INDEX.parent)
        machine=f"[JSON]({rel}/record.json)"
        if has_ext: machine+=f" · [Nonprofit extension]({rel}/nonprofit.json)"
        text.append(f"| {kind} | {md(name)} | [Markdown]({rel}/README.md) | {machine} |")
    text.extend(["","See the [data model](data-model.md), [reference schema](../schemas/reference-record.schema.json), and [organization schema](../schemas/organization.schema.json).",""])
    return "\n".join(text)

def generate(sources,organizations,check=False):
    records,index=collect_references(sources,organizations)
    want={folder/"README.md":render(folder,row,sources,index,records) for folder,row in records.values()}
    want[INDEX]=render_index(organizations,records)
    stale=[]
    for path,content in want.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8")!=content:stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(content,encoding="utf-8")
    return stale,len(records)
