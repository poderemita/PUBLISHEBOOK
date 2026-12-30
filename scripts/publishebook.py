"""PUBLISHEBOOK 2.0 — local production and evidence. Never publishes."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import os
from pathlib import Path
from workflow import ROOT, CFG, project, digest, read, local
from render import manuscript, build, filename, check_template
from quality import inspect
from parity import compare


def save(path,data):
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)


def folder(path):
    d = Path(path).resolve()
    if d.is_relative_to(ROOT):
        raise ValueError("Keep outputs outside the skill")
    d.mkdir(parents=True,exist_ok=True)
    if any(d.iterdir()):
        raise ValueError("Use an empty destination")
    return d


def check():
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONUTF8'] = '1'
    for profile in ("lulu","clube"):
        subprocess.run([sys.executable,"-B",str(ROOT/f"engines/{profile}/scripts/{profile}.py"),"check"],check=True)
    subprocess.run([sys.executable,"-B",str(ROOT/"scripts/test_edition.py")],check=True)
    subprocess.run([sys.executable,"-B","-m","unittest","discover","-s",str(ROOT/"tests")],check=True)


def valid_isbn(value):
    s = re.sub(r"[- ]","",value)
    return bool(re.fullmatch("97[89][0-9]{10}",s)) and sum(int(c)*(1 if i%2==0 else 3)
                   for i,c in enumerate(s))%10==0


def run(action,file,stage=None,out=None,evidence=None):
    p,plan,inputs,body = project(file)
    for role,value in p.get("isbn",{}).items():
        if not valid_isbn(value):
            plan["pending"].setdefault(role,[]).append("Invalid ISBN-13 checksum or format")
    if action=="plan":
        return plan
    if not plan["products"] or plan["questions"]:
        raise ValueError("Resolve products and medium before production")
    if action=="build" and p["task"] not in ("produce","full","cover"):
        raise ValueError("Use a production task to build files")
    if p["task"]=="cover" and set(plan["products"])-{"front","wrap"}:
        raise ValueError("Cover task cannot build an interior")
    stage = folder(stage) if action=="build" else Path(stage).resolve(strict=True)
    if stage.is_relative_to(ROOT):
        raise ValueError("Keep staging outside the skill")
    ast = None
    if body and set(plan["products"])-{"front","wrap"}:
        ast = manuscript(body,inputs["project"].parent,plan)
    manifest = stage/"candidate.json"
    old = {} if action=="build" or not manifest.exists() else read(local(stage,"candidate.json"))
    if old and old.get("inputs")!=plan["inputs"]:
        raise ValueError("Project or source changed. Rebuild affected candidates")
    if action=="deliver" and not old:
        raise ValueError("Delivery requires a build manifest")
    destination = folder(out) if action in ("audit","deliver") else None
    if destination and (destination.is_relative_to(stage) or stage.is_relative_to(destination)):
        raise ValueError("Use separate staging and evidence or delivery folders")
    results = {}
    for role in plan["products"]:
        try:
            if action=="build":
                need = {"wrap":["wrap_art"],"front":["cover"]}.get(role,["source","title","author"])
                for key in need:
                    if not p.get(key):
                        plan["pending"].setdefault(role,[]).append("Missing project input: "+key)
            if role in plan["pending"]:
                results[role] = dict(mechanical="REQUIRED",errors=plan["pending"][role])
                continue
            if role=="wrap":
                check_template(p,inputs)
            name = filename(role,plan["platform"],inputs)
            path = stage/name
            if action=="build":
                if path.exists() or path.is_symlink():
                    raise ValueError("Refusing to overwrite an existing candidate")
                build(role,p,plan,inputs,ast,path)
            path = local(stage,name)
            if old and old.get("artifacts",{}).get(role,{}).get("sha256")!=digest(path):
                raise ValueError("Candidate hash mismatch")
            results[role] = inspect(path,role,p,plan,destination if action=="audit" else None)
            if ast and role not in ("wrap","front"):
                data = results[role]
                data["text_parity"] = compare(ast,path)
                if data["text_parity"]["status"]!="PASS":
                    data["required"].append("Review unmatched text against the source")
            if role in ("wrap","front") and "review" in inputs:
                data = results[role]
                review = read(inputs["review"])
                if review.get("asset_sha256")==data["sha256"]:
                    scores = review["scores"]
                    weights = CFG["weights"]
                    if not review.get("reviewer") or not review.get("rationale") or any(
                            type(scores.get(k)) not in (int,float) or not 0<=scores[k]<=10 for k in weights):
                        raise ValueError("Incomplete cover assessment")
                    data["creative_score_out_of_100"] = round(sum(scores[k]*v for k,v in weights.items())/10,2)
                else:
                    data["required"].append("Cover review does not match this candidate")
        except Exception as exc:
            results[role] = dict(mechanical="FAIL",errors=[str(exc) or type(exc).__name__])
    if results.get("wrap",{}).get("mechanical")=="PASS" and "interior" in results:
        pages = results["interior"].get("details",{}).get("pages")
        if not pages or pages!=p.get("print",{}).get("pages"):
            results["wrap"]["mechanical"]="FAIL"
            results["wrap"]["errors"].append("Unconfirmed final page count")
    passed = all(v["mechanical"]=="PASS" for v in results.values())
    aggregate = "FAIL" if any(v["mechanical"]=="FAIL" for v in results.values()) else "PASS" if passed else "REQUIRED"
    status = {k:"REQUIRED" for k in plan["gates"]}
    status["Q11"] = "PASS" if passed and old else aggregate if not passed else "UNVERIFIED"
    status["Q07"] = aggregate
    if "epub" in results and results["epub"].get("details",{}).get("Ace",{}).get("status")=="FAIL":
        status["Q08"]="FAIL"
    result = dict(version=CFG["version"],**plan,artifacts=results,stage_status=status,
                  mechanical=aggregate,submission_ready=False,
                  release="LOCAL_CANDIDATE",action=action)
    if action=="build":
        save(manifest,result)
    if action=="audit":
        save(destination/"audit.json",result)
    if action=="deliver":
        if not passed:
            raise ValueError("Cannot copy failed candidates. Inspect validation results")
        if evidence:
            record = read(evidence)
            if (record.get("action")!="audit" or record.get("inputs")!=plan["inputs"]
                    or record.get("mechanical")!="PASS" or record.get("review_sha256")!=plan.get("review_sha256")):
                raise ValueError("Audit is stale, incomplete, or failed")
            for role,data in results.items():
                previous = record["artifacts"][role]
                if previous["sha256"]!=data["sha256"] or previous["mechanical"]!="PASS":
                    raise ValueError("Audit artifact mismatch")
                if role=="epub":
                    for tool in ("Ace","EPUBCheck"):
                        check_result = previous["details"][tool]
                        if check_result["status"]=="FAIL":
                            raise ValueError("External validation failed")
                        if tool=="Ace" and check_result["status"]=="PASS":
                            if check_result.get("epub_sha256")!=data["sha256"] or not check_result.get("report_files"):
                                raise ValueError("Ace identity or report missing")
                            for item in check_result["report_files"]:
                                if digest(local(Path(evidence).resolve().parent/"ace",item["file"]))!=item["sha256"]:
                                    raise ValueError("Changed Ace report")
                        data["details"][tool] = {k:check_result[k] for k in ("status","version","ace_version")
                                                 if k in check_result}
                        if check_result["status"]=="PASS":
                            data["required"].remove(tool)
            result["audit_sha256"]=digest(evidence)
        title = p.get("title") or "Book"
        title = re.sub(r'[<>:"/\\|?*\x00-\x1f]',"-",title).strip(" .")
        if not title or re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?",title):
            raise ValueError("Choose a portable book title")
        for role,data in results.items():
            src = local(stage,data["file"])
            relative = Path("Images" if role in ("front","wrap") else ".")/(title+" - "+role+src.suffix)
            target = destination/relative
            target.parent.mkdir(exist_ok=True)
            with src.open("rb") as r,target.open("xb") as w:
                shutil.copyfileobj(r,w)
            if digest(target)!=data["sha256"]:
                raise ValueError("Delivery verification failed")
            data["canonical_path"]=relative.as_posix()
            data["file"]=target.name
        result["release_history"]={"current_approved":None,"previous_approved":None,"active_candidate":plan["inputs"]["project"]}
        result["title"]=title
        result["author"]=p.get("author")
        save(destination/"MASTER.json",result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    for name in ("plan","build","validate","audit","deliver","check"):
        cmd = commands.add_parser(name)
        if name!="check":
            cmd.add_argument("project",type=Path)
        if name not in ("check","plan"):
            cmd.add_argument("--stage",type=Path,required=True)
        if name in ("audit","deliver"):
            cmd.add_argument("--out",type=Path,required=True)
        if name=="deliver":
            cmd.add_argument("--evidence",type=Path,help="Exact audit.json to reconcile with the handoff")
    args = parser.parse_args()
    if args.action=="check":
        check()
        return
    try:
        result = run(args.action,args.project,getattr(args,"stage",None),getattr(args,"out",None),
                     getattr(args,"evidence",None))
    except Exception as e:
        parser.error(str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result.get("mechanical") in ("FAIL","REQUIRED"):
        raise SystemExit(1 if result["mechanical"]=="FAIL" else 2)


if __name__=="__main__":
    main()
