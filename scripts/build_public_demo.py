"""Build a static, isolated replay without runtime or model credentials."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

PUBLIC_FILM_URL = "https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view"


def build(output: Path, film: Path | None = None):
    if film is not None:
        film = film.resolve()
        if not film.is_file() or film.suffix.lower() != ".mp4":
            raise ValueError("Film must be an existing .mp4 file")
        with film.open("rb") as handle:
            header = handle.read(12)
        if len(header) < 12 or header[4:8] != b"ftyp":
            raise ValueError("Film must contain an MP4 ftyp header")
    root=Path(__file__).resolve().parents[1]
    recordings=root / "results/agntid/live-acceptance-scoped.json"
    study=json.loads(recordings.read_text(encoding="utf-8"))
    pair_path=root / "results/agntid/intent-pair-inc_d6132fecaeff43099da3.json"
    pair=json.loads(pair_path.read_text(encoding="utf-8"))
    for outcome in pair["outcomes"]:
        observed=outcome["client_observed"]
        original=observed.get("runtime_payload",{})
        for line in original.get("runtime_text",[]):
            if line.startswith("Error executing tool "):
                decoded=json.loads(line.partition(": ")[2])
                if isinstance(decoded.get("__agntid_execution_flow"),dict):
                    observed["runtime_payload"]={**decoded,"recorded_original_runtime_text":original["runtime_text"]}
                    observed["presentation_normalization"]="PARSED_CAPTURED_NATIVE_ERROR_JSON"
                    break
        flow=observed.get("runtime_payload",{}).get("__agntid_execution_flow",{})
        if flow.get("final_outcome")=="denied":
            observed["outcome"]="DENY"
        elif flow.get("final_outcome")=="success" and observed.get("ok") is True:
            observed["outcome"]="ALLOW"
    payload={"mode":"RECORDED_DEMO", "source":"ACTUAL_CAPTURED_AGNTID_RUNS", "new_external_effects":0,
        "source_digest":study["manifest"]["source"]["source_digest"],
        "recorded_at":study["manifest"]["started_epoch"],
        "cases":{row["case"]:{key:row[key] for key in ("snapshot","events","worker")} for row in study["records"]},
        "intent_pair":pair,
        "receipts":{"scenario_sha256":hashlib.sha256(recordings.read_bytes()).hexdigest(),
                    "intent_pair_sha256":hashlib.sha256(pair_path.read_bytes()).hexdigest()}}
    static=root / "aftermath/static"
    (static / "demo-recordings.json").write_text(json.dumps(payload,separators=(",",":")),encoding="utf-8",newline="")
    output=output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    shutil.copytree(static,output / "static",dirs_exist_ok=True,ignore=shutil.ignore_patterns("film.html"))
    # A reused output directory must not retain a previous optional video bundle.
    (output / "static/film.html").unlink(missing_ok=True)
    index=(static / "index.html").read_text(encoding="utf-8")
    index=index.replace('<head>','<head><script src="/demo-config.js"></script>',1)
    if '/static/demo-client.js' not in index:
        index=index.replace('<script src="/static/app.js"', '<script src="/static/demo-client.js" defer></script><script src="/static/app.js"')
    (output / "index.html").write_text(index,encoding="utf-8",newline="")
    (output / "demo-config.js").write_text("window.AFTERMATH_PUBLIC_DEMO=true;\n",encoding="utf-8",newline="")
    if film is not None:
        shutil.copyfile(static / "film.html", output / "film.html")
        target = output / "aftermath-demo-2k.mp4"
        if film != target:
            shutil.copyfile(film, target)
    else:
        (output / "film.html").unlink(missing_ok=True)
        (output / "aftermath-demo-2k.mp4").unlink(missing_ok=True)
    redirects = [] if film is not None else [
        {"source": "/film", "destination": PUBLIC_FILM_URL, "permanent": False},
        {"source": "/film.html", "destination": PUBLIC_FILM_URL, "permanent": False},
    ]
    (output / "vercel.json").write_text(json.dumps({"cleanUrls":True,"redirects":redirects,"headers":[{"source":"/(.*)","headers":[
        {"key":"X-Content-Type-Options","value":"nosniff"},{"key":"Referrer-Policy","value":"no-referrer"},
        {"key":"Permissions-Policy","value":"camera=(), microphone=(), geolocation=()"},
        {"key":"Content-Security-Policy","value":"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"}]}]},indent=2),encoding="utf-8",newline="")
    print(json.dumps({"output":str(output),"cases":len(payload["cases"]),"mode":"RECORDED_DEMO","backend_credentials":"NONE"}))
    return payload


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path(".runtime-public-demo"))
    parser.add_argument("--film",type=Path,default=None,help="Include a verified local MP4 and its player page")
    args=parser.parse_args()
    build(args.output, film=args.film)
