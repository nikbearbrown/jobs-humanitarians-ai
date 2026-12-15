#!/usr/bin/env python3
"""Project only independently rechecked company names, websites and navigation."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from match_public_org_ids import ROOT, dump, name, read

PIN = "10277b848a951c7cf48cac1508a5b7435bfffdab"
REPO = "https://github.com/nikbearbrown/startup-jobs"
DATE = "2026-12-15"
AUDIT = ROOT / "evidence/startup-directory"
BOARD_PROVIDERS = {
    "boards.greenhouse.io": "Greenhouse", "job-boards.greenhouse.io": "Greenhouse",
    "jobs.lever.co": "Lever", "jobs.ashbyhq.com": "Ashby", "apply.workable.com": "Workable",
    "careers.jobscore.com": "JobScore", "jobs.smartrecruiters.com": "SmartRecruiters",
    "jobs.jobvite.com": "Jobvite", "jobs.gem.com": "Gem",
    "breezy.hr": "Breezy", "recruitee.com": "Recruitee", "myworkdayjobs.com": "Workday",
    "paylocity.com": "Paylocity", "applytojob.com": "JazzHR", "rippling.com": "Rippling",
    "careers-page.com": "Manatal", "jobs.polymer.co": "Polymer", "jobs.gusto.com": "Gusto"
}

def host(url):
    return (urlsplit(url or "").hostname or "").lower().removeprefix("www.")

def projection(checkout):
    assert subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip() == PIN
    assert not subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "data/"], text=True).strip()
    companies = {row["id"]: row for row in read(checkout / "data/companies.json")}
    reviews = read(AUDIT / "site-checks.json")
    assert set(companies) == {row["id"] for row in reviews} and len(companies) == len(reviews)
    manifest = read(ROOT / "manifest.json")
    records = {p: read(ROOT / "records" / p) for p in manifest["paths"]}
    sources = read(ROOT / "sources.json")
    by_name, by_host = defaultdict(set), defaultdict(set)
    id_to_path = {}
    for path, rec in records.items():
        if rec["record_type"] == "organization":
            oid = rec["organization_id"]
            id_to_path[oid] = path
            by_name[name(rec["display_name"]["value"])].add(oid)
            h = host(rec["website_url"]["value"])
            if h:
                by_host[h].add(oid)
    decisions = []
    new = {r["id"] for r in reviews if (ROOT / "records" / f'organizations/companies/{r["id"]}/record.json').exists()
           and "startup-site-" + r["id"] in sources}

    for v in reviews:
        oid = v["id"]
        c = companies[oid]
        row = {"source_id": oid, "status": v["status"], "record_path": None, "routes_published": 0}
        decisions.append(row)
        if v["status"] != "verified":
            continue
        assert c["review_status"] == "reviewed" and host(c["website"]) == host(v["website"])
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", oid)
        h, n = host(v["website"]), name(c["name"])
        p = f"organizations/companies/{oid}/record.json"
        identity = by_name[n] & by_host[h]
        collisions = (by_name[n] | by_host[h]) - identity
        if collisions or len(identity) > 1 or (not identity and oid in id_to_path):
            row["status"] = "possible_duplicate_review"
            continue
        if identity:
            existing_id = next(iter(identity))
            p = id_to_path[existing_id]
            if records[p]["organization_type"] != "company":
                row["status"] = "existing_noncompany"
                continue
            row["status"] = "added" if existing_id in new else "already_in_dataset"
            rec = records[p]
        else:
            rec = read(ROOT / "templates/company.json")
            rec["organization_id"] = oid
            sid = "startup-site-" + oid
            sources[sid] = dict(title=c["name"] + " official website", url=v["website"],
                                source_type="official_organization_page", checked_on=DATE,
                                reuse="Company operating name and public homepage URL only; no source prose.")
            sources["startup-jobs-pinned-directory"] = dict(title="Startup Jobs reviewed company directory",
                url=f"{REPO}/blob/{PIN}/data/companies.json", source_type="public_research_directory",
                checked_on=DATE, reuse="Discovery key and factual identity corroboration only; no descriptions copied.")
            for field, value in (("display_name", c["name"]), ("website_url", v["website"])):
                rec[field].update(value=value, review_status="source_checked", evidence=[
                    dict(source_id=sid, locator="Recognizable company name in official website text or metadata"),
                    dict(source_id="startup-jobs-pinned-directory", locator="Reviewed company key: " + oid)])
                rec["value_status"][field] = "populated"
            records[p] = rec
            row["status"] = "added"
            by_name[n].add(oid)
            by_host[h].add(oid)
            id_to_path[oid] = p
        row["record_path"] = p
        for i, route in enumerate(v["routes"], 1):
            if route["status"] != "verified":
                continue
            rh, sh = host(route["url"]), host(route["source"])
            assert sh == h and all(urlsplit(route[k]).scheme == "https" for k in ("url", "source"))
            provider = next((v for domain, v in BOARD_PROVIDERS.items() if rh == domain or rh.endswith("." + domain)), None)
            if rh != h and provider is None:
                continue
            comparable = lambda u: (host(u), urlsplit(u).path.rstrip("/"))
            sid = f"startup-route-{oid}-{i}"
            existing = next((r for r in rec["recruiting_routes"] if comparable(r["route_url"]) == comparable(route["url"])), None)
            if existing:
                row["routes_published"] += any(e["source_id"] == sid for e in existing["evidence"])
                continue
            sources[sid] = dict(title=c["name"] + " official recruiting navigation", url=route["source"],
                                source_type="official_organization_page", checked_on=DATE,
                                reuse="Public navigation link only; no posting content, headcount, or vacancy evidence.")
            board_path = unquote(urlsplit(route["url"]).path).strip("/")
            path_candidates = {"Greenhouse", "Lever", "Ashby", "Workable", "Gem"}
            board_key = board_path if provider in path_candidates and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", board_path) else None
            rec["recruiting_routes"].append(dict(
                route_type="official_careers_page" if rh == h else "verified_board",
                route_url=route["url"], scope="Company recruiting navigation. Current vacancies not verified.",
                evidence=[dict(source_id=sid, locator="Direct link from company site to a reachable recruiting destination")],
                review_status="source_checked", ats_provider=provider, board_key=board_key,
                link_ownership="employer", verified_on=DATE, verification_status="verified", geography_scope=[]))
            rec["value_status"]["recruiting_routes"] = "populated"
            row["routes_published"] += 1
        if row["status"] == "added":
            if not rec["recruiting_routes"] and v["routes"]:
                rec["value_status"]["recruiting_routes"] = "unknown"
            md = [f"# {rec['display_name']['value']}", "", f"[Official website]({rec['website_url']['value']}) · [JSON record](record.json)", ""]
            if rec["recruiting_routes"]:
                md += ["## Recruiting", ""] + [f"- [Careers]({r['route_url']})" + (f" ({r['ats_provider']})" if r['ats_provider'] else "") for r in rec["recruiting_routes"]]
                md += ["", "These links are where to look for jobs, not confirmation of openings.", ""]
            else:
                md += ["No careers route is verified in this snapshot.", ""]
            md += ["Legal employer, headquarters, and sponsorship have not been established.", ""]
            md += [f"[Reviewed directory source]({REPO}/blob/{PIN}/data/companies.json)", ""]
            dest = (ROOT / "records" / p).with_name("README.md")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text("\n".join(md))
        if not (ROOT / "records" / p).exists() or read(ROOT / "records" / p) != rec:
            dump(ROOT / "records" / p, rec)

    counts = Counter()
    coverage = defaultdict(Counter)
    for rec in records.values():
        t = (rec.get("organization_type") or rec["record_type"]).replace("_", "-")
        counts[t] += 1
        for k, v in rec["value_status"].items():
            coverage[t, k][v] += 1
    dump(ROOT / "sources.json", dict(sorted(sources.items())))
    dump(ROOT / "manifest.json", {**manifest, "record_count": len(records), "records_by_type": dict(sorted(counts.items())),
                                  "paths": sorted(records), "source_count": len(sources)})
    dump(ROOT / "coverage.json", {t:{f:dict(c) for (k,f),c in sorted(coverage.items()) if k==t} for t in sorted(counts)})
    (ROOT / "records.jsonl").write_text("".join(json.dumps(records[p], ensure_ascii=False, separators=(",", ":"))+"\n" for p in sorted(records)))
    summary = dict(source_commit=PIN, checked_on=DATE, rows_reviewed=len(companies),
                   source_review_status=dict(Counter(c["review_status"] for c in companies.values())),
                   decisions=dict(Counter(row["status"] for row in decisions)),
                   routes_published=sum(row["routes_published"] for row in decisions),
                   dataset_records=len(records), current_vacancies_verified=0)
    dump(AUDIT / "decisions.json", decisions)
    dump(AUDIT / "summary.json", summary)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    projection(Path(sys.argv[1]))
