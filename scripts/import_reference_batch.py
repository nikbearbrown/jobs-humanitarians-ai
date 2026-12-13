"""Import a pinned O*NET reference release and two organization identity sources."""
import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from build import ROOT

ONET = 'https://www.onetcenter.org/dl_files/database/db_31_0_text.zip'
SEC = 'https://www.sec.gov/files/company_tickers_exchange.json'
MASS = 'https://www.massrobotics.org/startups/massrobotics-resident-startups/'
LICENSE = 'O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under CC BY 4.0; reformatted and joined. See https://www.onetcenter.org/license_db.html for exceptions and required attribution.'
RATINGS = {'Essential Skills': ('skill','essential_skill','skills'), 'Transferable Skills': ('skill','transferable_skill','skills'), 'Knowledge': ('knowledge','knowledge','knowledge'), 'Abilities': ('ability','ability','abilities')}
PRIORITY = set('AAPL MSFT GOOGL AMZN NVDA AMD INTC QCOM AVGO META IBM ORCL CRM ADBE ADSK NOW PLTR SNOW DDOG MDB NET CRWD ZS PANW HUBS TWLO DOCN PATH ROK ABBNY TER ZBRA TSLA ISRG VEEV GEHC TDOC GH TEM ANET SNPS CDNS FSLY MANH BMRN'.split())

def dump(p,x,compact=False):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=None if compact else 2,allow_nan=False)+'\n',encoding='utf-8')

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def slug(s):
    return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')

def fact(v,src,loc,state='source_checked'):
    return {'value':v,'evidence':[{'source_id':src,'locator':loc}],'review_status':state}

def reference(kind,id,label,desc,src,loc,facts,notes,state='source_checked'):
    return dict(schema_version='0.1.0',record_type=kind,entity_id=id,visibility='internal',display_name=fact(label,src,loc,state),description=fact(desc,src,loc,state),facts=facts,relations=[],notes=notes)

def org(id,label,desc,src,loc):
    return dict(schema_version='0.1.0',record_type='organization',organization_id=id,organization_type='company',visibility='internal',display_name=fact(label,src,loc),description=fact(desc,src,loc))

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    for field in ('onet','sec','mass','tracks'):
        p.add_argument('--'+field,type=Path,required=True)
    p.add_argument('--checked-on',required=True)
    a=p.parse_args()
    registry=ROOT/'sources/registry.json'
    sources=load(registry)
    def src(id,title,url,reuse):
        sources[id]=dict(title=title,url=url,source_type='primary_source',checked_on=a.checked_on,reuse=reuse)
    src('onet-31','O*NET 31.0 Database (text release)',ONET,LICENSE)
    src('sec-ticker-exchange','SEC EDGAR CIK, ticker and exchange associations',SEC,'Factual registry identifiers only. Not a list of operating employers.')
    src('massrobotics-resident-directory','MassRobotics resident startup directory',MASS,'Names and publisher-listed website links; no description or image copied.')
    src('hai-course-track-titles','Design Engineering and Agentic AI course-track title crosswalk','https://github.com/nikbearbrown/design-engineering','Course title candidates from the maintainer-provided six-track list; not postings or reviewed occupational assignments.')
    schema=ROOT/'schemas/reference-record.schema.json'
    s=load(schema)
    categories=s['$defs']['skill_facts']['properties']['descriptor']['properties']['value']['properties']
    categories['category']={'enum':['essential_skill','transferable_skill']}
    dump(schema,s)
    with zipfile.ZipFile(a.onet) as z:
        def rows(name):
            return list(csv.DictReader(io.StringIO(z.read('db_31_0_text/'+name+'.txt').decode('utf-8-sig')),delimiter='\t'))
        occupations=rows('Occupation Data')
        content={r['Element ID']:r for r in rows('Content Model Reference')}
        counts=Counter()
        ids={}
        for f in (ROOT/'occupations').glob('*/record.json'):
            d=load(f); ids[d['facts']['classification']['value']['code']]=d['entity_id']
        used=set(ids.values())
        occ=defaultdict(lambda:dict(alternate_titles=[],reported_titles=[],ratings=[],related_occupations=[],software_examples=[]))
        for r in occupations:
            code,label=r['O*NET-SOC Code'],r['Title']
            if code in ids: continue
            id=slug(label)
            if id in used: id+='-'+slug(code)
            assert id not in used
            ids[code]=id; used.add(id)
            loc='Occupation Data.txt: '+code
            c=fact(dict(taxonomy='O*NET-SOC',code=code,release='31.0'),'onet-31',loc)
            dump(ROOT/'occupations'/id/'record.json',reference('occupation',id,label,r['Description'],'onet-31',loc,{'classification':c},['O*NET occupation description, reproduced as a reference. No individual job or credential requirement is implied.']))
            counts['new_occupations']+=1
        columns={}
        for name,key in [('Job Titles','alternate_titles'),('Sample of Reported Titles','reported_titles'),('Related Occupations','related_occupations'),('Software Skills','software_examples'),*[(n,'ratings') for n in RATINGS]]:
            rs=rows(name); names=list(rs[0])[1:]
            columns[name]=names
            for r in rs:
                code=r['O*NET-SOC Code']
                assert code in ids, (name,code)
                occ[code][key].append([name,*[r[k] for k in names]])
            counts['rows_'+name.lower().replace(' ','_')]=len(rs)
        descriptor_ids={}
        occupied={x.parent.name for x in ROOT.glob('*/*/record.json')}
        for name,(kind,cat,folder) in RATINGS.items():
            for code in sorted({r['Element ID'] for r in rows(name)}):
                matches=[load(x) for x in (ROOT/folder).glob('*/record.json')]
                known=next((m['entity_id'] for m in matches if m['facts']['descriptor']['value']['code']==code),None)
                if known is not None:
                    descriptor_ids[code]=known
                    continue
                entry=content[code]
                label=entry['Element Name']
                id=slug(label)
                if id in occupied: id=kind+'-'+id
                assert id not in occupied, (id,code)
                occupied.add(id); descriptor_ids[code]=id
                loc='Content Model Reference.txt: '+code
                d=fact(dict(vocabulary='O*NET',code=code,category=cat),'onet-31',loc)
                dump(ROOT/folder/id/'record.json',reference(kind,id,label,entry['Description'],'onet-31',loc,{'descriptor':d},['Occupation-level ratings are not measures of individual proficiency.']))
                counts['new_'+{'skill':'skills','knowledge':'knowledge_entries','ability':'abilities'}[kind]]+=1
        for code,id in ids.items():
            dump(ROOT/'occupations'/id/'onet-evidence.json',dict(source_id='onet-31',release='31.0',occupation_code=code,**occ[code]),compact=True)
        scales={r['Scale ID']:r for r in rows('Scales Reference')}
    names_by_role={slug(load(x)['display_name']['value']) for x in (ROOT/'occupations').glob('*/roles/*/record.json')}
    for row in load(a.tracks):
        label=row['input_title']; id=slug(label)
        if id in names_by_role: continue
        names_by_role.add(id)
        loc='Maintainer-provided six-track title list: '+label
        info=fact("Unresolved. Exact-title evidence is a search clue; context matches require review of actual duties.",'hai-course-track-titles',loc,'candidate')
        folder=ROOT/'occupations'/'unresolved'/'roles'/id
        dump(folder/'record.json',reference('role',id,label,'Candidate title for career and posting search. An occupation parent has not been assigned.','hai-course-track-titles',loc,{'mapping_basis':info},['This is a title candidate, not a job opening, a reviewed role definition or a separate SOC classification.'],'candidate'))
        clean={k:row[k] for k in ('input_title','track_memberships','match_status','occupation_candidates','onet_exact_title_evidence')}; clean['occupation_parent']=None
        for c in clean['occupation_candidates']: c['occupation_id']=ids[c['code']]
        dump(folder/'candidate-matches.json',clean)
        counts['new_role_candidates']+=1
    # MassRobotics snapshot was extracted from public directory cards only.
    for label,url in load(a.mass):
        id=slug(label)
        path=ROOT/'organizations'/'companies'/id/'record.json'
        url=url.strip()
        if path.exists() and load(path)['display_name']['evidence'][0]['source_id']!='massrobotics-resident-directory': continue
        loc='Resident Startups directory card: '+label
        d=org(id,label,'Listed by MassRobotics in its resident startup directory. This is an ecosystem listing, not a hiring or headquarters claim.','massrobotics-resident-directory',loc)
        if urlsplit(url).scheme=='https':
            d['website_url']=fact(url,'massrobotics-resident-directory',loc)
        dump(path,d);counts['new_massrobotics_companies']+=1
    sec=load(a.sec)
    assert sec['fields']==['cik','name','ticker','exchange']
    by_cik=defaultdict(list)
    for cik,name,ticker,exchange in sec['data']:
        by_cik[cik].append([name,ticker,exchange])
    for cik,entries in by_cik.items():
        primary=next((e for e in entries if e[1] in PRIORITY),None)
        if primary is None:continue
        label=primary[0];id='sec-'+str(cik)
        loc=f'CIK {cik:010d}; '+', '.join(sorted({e[1] for e in entries}))
        folder=ROOT/'organizations'/'companies'/id
        dump(folder/'record.json',org(id,label,'SEC EDGAR registrant selected as a company research lead. The registry identifies a filer, not necessarily a direct employer.','sec-ticker-exchange',loc))
        dump(folder/'sec-identity.json',dict(source_id='sec-ticker-exchange',cik=f'{cik:010d}',associations=entries))
        counts['new_sec_company_leads']+=1
    # Keep the complete SEC identity layer compact; it is not a set of employer profiles.
    dump(ROOT/'sources/sec-edgar-identity-index.json',dict(source_id='sec-ticker-exchange',checked_on=a.checked_on,fields=sec['fields'],data=sec['data']),compact=True)
    counts.update(occupation_source_rows=len(occupations),descriptor_source_codes=len(descriptor_ids),sec_snapshot_associations=len(sec['data']),sec_snapshot_registrants=len(by_cik))
    # Derive totals from this batch's namespaces so an unchanged replay preserves its manifest.
    counts['new_occupations']=sum(load(x)['display_name']['evidence'][0]['source_id']=='onet-31' for x in ROOT.glob('occupations/*/record.json'))
    for folder, count in [('skills','new_skills'),('knowledge','new_knowledge_entries'),('abilities','new_abilities')]:
        counts[count]=sum(load(x)['display_name']['evidence'][0]['source_id']=='onet-31' for x in (ROOT/folder).glob('*/record.json'))
    counts['new_role_candidates']=sum(1 for x in ROOT.glob('occupations/unresolved/roles/*/candidate-matches.json'))
    dump(registry,sources)
    dump(ROOT/'manifests/reference-expansion-2026-12-12.json',dict(visibility='internal',retrieved_on_et=a.checked_on,counts=dict(counts),source_sha256={k:digest(getattr(a,k)) for k in ('onet','sec','mass','tracks')},onet_layouts=columns,onet_scales=scales,occupation_ids=ids,descriptor_ids=descriptor_ids))
    print(json.dumps(dict(counts),indent=2))

if __name__=='__main__': main()
