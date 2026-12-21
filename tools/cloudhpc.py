#!/usr/bin/env python3
"""cloudHPC (cloud.cfdfeaservice.it) API v2 client for the Ou Fig. 7b cloud sweep.

    python3 tools/cloudhpc.py <command> [options]

  catalog                       instance sizes, RAM types, script names (free; read-only)
  storage [PATH]                list a storage folder (free)
  jobs                          list simulations, newest first (free)
  status ID                     one simulation: status, cpu_hrs, cost, ip_address (free)
  wait ID [--every=300]         poll until it leaves PENDING/RUNNING/STOPPING (free)
  estimate CASEDIR --cpu=6 [--sps=0.30]   vCPU-hour estimate, nothing sent
  upload ARCHIVE                upload a case archive to the storage root (no vCPU-hours)
  submit FOLDER --cpu=N --ram=highcore --script=openFoam-v2506 --sps=0.30 [--confirm=PHRASE]
                                N must be offered by the catalogue AND equal the case's
                                decomposeParDict (simple); ram must be highcore; always REGULAR
                                BILLS vCPU-HOURS. Without --confirm it only prints the
                                estimate and the exact confirmation phrase, and exits.
  stop ID [--hard]              soft stop (SIGTSTP, keeps results) / hard (SIGINT, deletes them)
  sync ID                       ask the platform to copy current results to storage
  download FOLDER --into=cases/ou-steel/NAME --bundle=cases/ou-steel/cloud/NAME [--job=ID]
                                fetch the results and unpack them into the layout the local
                                tools expect (see unpack())

API facts used here (docs.cloudhpc.cloud + the vendor's pythonSDK / exampleAPI, read
2026-12-10; setup doc sec. 21): base https://cloud.cfdfeaservice.it/api/v2; header
X-API-Key; success {"response": ...}, error {"errors": [...]}; 100 calls/hour on free
accounts. Status codes 10 COMPLETED, 20 PENDING, 30 RUNNING, 40 STOPPING, 50 STOPPED,
60 ERROR (COMPLETED can still be a failed run: read the logs).

CREDENTIALS. The API key is read from $CLOUDHPC_TOKEN, else from
~/.config/cloudhpc/token (outside the repo; also gitignored by pattern). It is never
printed: only its last 4 characters (CLAUDE.md HARD RULE). Never pass it on the command line.

NOTHING AUTO-SUBMITS. 'submit' is the only command that costs vCPU-hours. It prints the
estimate and refuses unless --confirm carries the exact phrase it printed, which encodes
the folder, the core count, the RAM type and the estimate; on a terminal it then also asks
for a typed 'yes'. The free tier is 300 vCPU-h; a 3.0 s run at 6 cores is ~150.
"""
import json, os, re, shutil, sys, tarfile, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = os.environ.get("CLOUDHPC_API_URL", "https://cloud.cfdfeaservice.it").rstrip("/")
if not BASE.endswith("/api/v2"):
    BASE += "/api/v2"
TOKEN_FILE = Path.home() / ".config" / "cloudhpc" / "token"
STATUS = {10: "COMPLETED", 20: "PENDING", 30: "RUNNING", 40: "STOPPING", 50: "STOPPED", 60: "ERROR"}
ACTIVE = {20, 30, 40}
FREE_TIER = 300.0
# Cloudflare in front of the API bans the default "Python-urllib" User-Agent
# (HTTP 403, error 1010 browser_signature_banned, 2026-12-10). A neutral client name,
# no user or project identity in it.
UA = "cloudhpc-api-client/1.0"
COMPILE_H = 0.1          # Allwmake measured 228 s on 1 core locally; the whole instance is billed


# ---------------------------------------------------------------- credentials
def token():
    t = os.environ.get("CLOUDHPC_TOKEN", "").strip()
    if not t and TOKEN_FILE.exists():
        t = TOKEN_FILE.read_text().splitlines()[0].strip() if TOKEN_FILE.read_text().strip() else ""
    if not t:
        sys.exit(f"no API key: set CLOUDHPC_TOKEN or put it on the first line of {TOKEN_FILE} "
                 f"(chmod 600). It must never be inside the repo.")
    return t


def masked(t):
    return "****" + t[-4:] if len(t) >= 4 else "****"


def scrub(text, t):
    """Remove the key from any text before it is printed (error bodies can echo headers)."""
    return text.replace(t, masked(t)) if t else text


# ---------------------------------------------------------------- HTTP
def api(method, path, body=None, t=None):
    t = t or token()
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"X-API-Key": t, "Accept": "application/json",
                                          "Content-Type": "application/json", "User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                used = r.headers.get("x-ratelimit-hourly-used")
                lim = r.headers.get("x-ratelimit-hourly-limit")
                if used and lim and int(used) > 0.8 * int(lim):
                    print(f"  [rate limit: {used}/{lim} calls this hour]", file=sys.stderr)
                payload = json.loads(r.read() or b"{}")
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                wait = int(e.headers.get("Retry-After", "60"))
                print(f"  429 rate-limited, waiting {wait} s", file=sys.stderr); time.sleep(wait); continue
            msg = e.read().decode(errors="replace")
            sys.exit(f"HTTP {e.code} on {method} {path}: {scrub(msg, t)[:500]}")
        except urllib.error.URLError as e:
            sys.exit(f"cannot reach {BASE}: {e.reason}")
    if isinstance(payload, dict) and payload.get("errors"):
        sys.exit(f"API error on {method} {path}: {scrub(json.dumps(payload['errors']), t)[:500]}")
    return payload.get("response") if isinstance(payload, dict) else payload


def put_file(url, path):
    with open(path, "rb") as f:
        req = urllib.request.Request(url, data=f.read(), method="PUT",
                                     headers={"Content-Type": "application/octet-stream", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=3600) as r:
        return r.status


def get_file(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=3600) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


# ---------------------------------------------------------------- read-only commands
def cmd_catalog():
    t = token()
    print(f"key {masked(t)}  base {BASE}")
    cpus, rams, scripts = (api("GET", p, t=t) for p in
                           ("/simulation/view-cpu", "/simulation/view-ram", "/simulation/view-scripts"))
    print("vCPU options :", cpus)
    print("RAM types    :", rams)
    of = [s for s in scripts if "foam" in s.lower()]
    print("OpenFOAM scripts:", of)
    print("all scripts  :", len(scripts))
    want = [s for s in of if "2506" in s]
    print("v2506 script string:", want if want else "NONE LISTED -- ask the vendor which string runs ESI v2506")


def cmd_storage(path=""):
    if path:
        item = api("POST", "/storage/view-by-path", {"path": path})
        items = item if isinstance(item, list) else [item]
        for it in items:
            print(json.dumps(it))
        folder = next((it for it in items if str(it.get("type", "")).lower() in ("dir", "folder", "directory")), None)
        if not folder:
            return
        lst = api("GET", f"/storage/index/name/asc/parent_id/{folder['id']}/1")
    else:
        lst = api("GET", "/storage/index/name/asc/1")
    for it in (lst or []):
        print(f"  {it.get('id')!s:>10}  {it.get('type', ''):6}  {it.get('size', ''):>12}  {it.get('name')}")


def show(s):
    st = s.get("status")
    print(f"  id {s.get('id')}  {STATUS.get(st, st)}  folder {s.get('folder')}  script {s.get('script')}  "
          f"cpu {s.get('cpu')} ram {s.get('ram')} regular(nopre) {s.get('nopre')}")
    print(f"  submitted {s.get('idate')}  ended {s.get('edate')}  cpu_hrs {s.get('cpu_hrs')}  "
          f"cost {s.get('cost')}  ip_address {s.get('ip_address')}")


def cmd_jobs():
    for s in api("GET", "/simulation/index-short/id/desc/1") or []:
        show(s)


def cmd_status(jid):
    s = api("GET", f"/simulation/view-short/{jid}")
    show(s)
    return s


def cmd_wait(jid, every=300):
    while True:
        s = api("GET", f"/simulation/view-short/{jid}")
        print(time.strftime("%H:%M:%S"), end=""); show(s)
        if s.get("status") not in ACTIVE:
            return s
        time.sleep(every)


# ---------------------------------------------------------------- cost
def case_steps(casedir):
    cd = (Path(casedir) / "system/controlDict").read_text()
    g = lambda k: float(re.search(rf"^{k}\s+([0-9.eE+-]+)\s*;", cd, re.M).group(1))
    return round(g("endTime") / g("maxDeltaT"))


def estimate(casedir, cpu, sps):
    steps = case_steps(casedir)
    hours = steps * sps / 3600 + COMPILE_H
    return steps, hours, cpu * hours


def cmd_estimate(casedir, cpu, sps):
    steps, h, vh = estimate(casedir, cpu, sps)
    print(f"  {steps} steps x {sps} s/step + {COMPILE_H} h compile = {h:.2f} h wall; x {cpu} vCPU "
          f"= {vh:.1f} vCPU-h ({100*vh/FREE_TIER:.0f} % of the {FREE_TIER:g} free)")
    print("  The whole instance is billed for its whole run time, compile included (docs: MONITOR).")


# ---------------------------------------------------------------- costs nothing in vCPU-h
def cmd_upload(archive):
    """Upload in the layout the API launcher expects (job 95219, 2026-12-10): the archive
    goes INSIDE a storage folder (dirname = folder) with the case files at the archive
    root, no wrapper folder -- what the vendor's cloudHPCexec does. The launcher then
    "uncompresses ... files inside folder" at job start. An archive at the storage ROOT
    (the web-app method) is NOT found by the API launcher: 'cd: FOLDER: No such file'.
    The verified bundle (one top folder) is repacked without its wrapper; every member is
    checked byte-identical before anything is sent."""
    a = Path(archive).resolve()
    folder = re.sub(r"\.(tar\.gz|tgz)$", "", a.name)
    with tarfile.open(a) as tf:
        mem = [m for m in tf.getmembers()]
        tops = {m.name.split("/")[0] for m in mem}
        if tops != {folder}:
            sys.exit(f"archive must hold exactly one top folder named {folder}; has {tops}")
        bad = [m.name for m in mem if re.search(r"[,()'$~\"#]", m.name)]
        if bad:
            sys.exit(f"names the platform rejects: {bad[:5]}")
        stage = Path(tempfile.mkdtemp(prefix=f"cloudhpc-up-{folder}-"))
        tf.extractall(stage)
    src = stage / folder
    out = stage / "upload.tar.gz"
    with tarfile.open(out, "w:gz") as tf:
        for child in sorted(src.iterdir()):
            tf.add(child, arcname=child.name)
    # byte-identical check: every regular file of the verified archive, by content
    import hashlib
    h = lambda b: hashlib.sha256(b).hexdigest()
    with tarfile.open(a) as A, tarfile.open(out) as B:
        fa = {m.name.split("/", 1)[1]: h(A.extractfile(m).read()) for m in A.getmembers() if m.isfile()}
        fb = {m.name: h(B.extractfile(m).read()) for m in B.getmembers() if m.isfile()}
    if fa != fb:
        sys.exit(f"repacked archive differs from the verified one: {sorted(set(fa.items()) ^ set(fb.items()))[:5]}")
    print(f"  repacked without wrapper: {len(fb)} files, all byte-identical to {a.name}; "
          f"upload.tar.gz sha256 {h(out.read_bytes())[:16]}..., {out.stat().st_size/1e6:.2f} MB")
    t = token()
    print(f"upload upload.tar.gz into storage folder {folder}; key {masked(t)}")
    r = api("POST", "/storage/upload-url", {"dirname": folder, "filename": "upload.tar.gz",
                                            "contentType": "application/octet-stream"}, t=t)
    url = r.get("url") if isinstance(r, dict) else r
    print("  PUT ->", put_file(url, out))
    api("DELETE", "/user/delete-cache", t=t)
    print(f"  done; submit with folder {folder} (the launcher extracts it at job start)")
    shutil.rmtree(stage)


def cmd_stop(jid, hard=False):
    sig = "SIGINT" if hard else "SIGTSTP"
    if hard:
        print("HARD stop: the platform DELETES this run's results.")
    print(api("PUT", f"/simulation/stop/{jid}", {"signal": sig}))


def cmd_sync(jid):
    print(api("PUT", f"/simulation/sync/{jid}"))


# ---------------------------------------------------------------- BILLS
REQUIRED_RAM = "highcore"   # user, 2026-12-10: no hyper-threading (standard 6 HT vCPU = 3 cores)


def case_nproc(casedir):
    dp = (Path(casedir) / "system/decomposeParDict").read_text()
    n = int(re.search(r"^numberOfSubdomains\s+(\d+)\s*;", dp, re.M).group(1))
    meth = re.search(r"^method\s+(\w+)\s*;", dp, re.M).group(1)
    return n, meth


def cmd_submit(folder, cpu, ram, script, sps, regular, casedir, confirm):
    if not casedir:
        casedir = Path(__file__).resolve().parent.parent / "cases/ou-steel/cloud" / folder
    # refusals that need no API call
    if ram != REQUIRED_RAM:
        sys.exit(f"refused: ram must be {REQUIRED_RAM} (no hyper-threading); got {ram}")
    if not regular:
        sys.exit("refused: spot instances can be rebooted mid-run; every submission is regular")
    n, meth = case_nproc(casedir)
    if meth != "simple" or n != cpu:
        sys.exit(f"refused: the case decomposes {meth} into {n}; --cpu must equal it and the method "
                 f"must be simple (vendor: simple kept as-is, hierarchical rewritten, scotch breaks y-symmetry)")
    # free catalogue checks: a wrong name fails the submission after it is queued
    t = token()
    cpus = api("GET", "/simulation/view-cpu", t=t)
    if cpu not in cpus:
        sys.exit(f"refused: {cpu} vCPU is not offered; the catalogue offers {cpus}")
    if ram not in api("GET", "/simulation/view-ram", t=t):
        sys.exit(f"refused: RAM type {ram} not in the catalogue")
    if script not in api("GET", "/simulation/view-scripts", t=t):
        sys.exit(f"refused: script {script} not in the catalogue (ESI v2506 is 'openFoam-v2506')")
    steps, h, vh = estimate(casedir, cpu, sps)
    phrase = f"SUBMIT-{folder}-{cpu}x{ram}-{vh:.0f}vCPUh"
    print("=" * 78)
    print(f"  THIS BILLS vCPU-HOURS.  folder {folder}  script {script}  {cpu} vCPU  RAM type {ram}  "
          f"{'REGULAR (nopre 1)' if regular else 'SPOT (may be rebooted)'}")
    print(f"  estimate: {steps} steps x {sps} s/step + {COMPILE_H} h compile = {h:.2f} h -> "
          f"{vh:.1f} vCPU-h of the {FREE_TIER:g} free ({100*vh/FREE_TIER:.0f} %)")
    print(f"  to submit, re-run with  --confirm={phrase}")
    print("=" * 78)
    if confirm != phrase:
        sys.exit("not submitted (no or wrong --confirm)")
    if sys.stdin.isatty() and input("type yes to submit: ").strip() != "yes":
        sys.exit("not submitted")
    body = {"cpu": int(cpu), "ram": ram, "script": script, "folder": folder, "nopre": 1 if regular else 0}
    jid = api("POST", "/simulation/add", body, t=t)
    jid = jid.get("id") if isinstance(jid, dict) else jid
    print(f"submitted: simulation id {jid}")
    log = Path(__file__).resolve().parent.parent / "results" / "cloudhpc-submissions.log"
    with open(log, "a") as f:
        f.write(f"{time.strftime('%F %T')} id {jid} folder {folder} cpu {cpu} ram {ram} script {script} "
                f"{'regular' if regular else 'spot'} estimate {vh:.1f} vCPU-h\n")


# ---------------------------------------------------------------- download + unpack
def media_link(file_id, t):
    for _ in range(60):
        r = api("GET", f"/storage/view-url/{file_id}", t=t)
        link = r.get("mediaLink") if isinstance(r, dict) else None
        if link:
            return link
        time.sleep(2)
    sys.exit(f"no download link for storage id {file_id}")


def unpack(staging, into, bundle):
    """Lay out cases/ou-steel/NAME the way pool_width / deposit_area / penetration /
    section_shape / energy_audit expect: the bundle's constant/ (incl. polyMesh) and
    system/ and 0/ (from the local bundle copy: identical to what was uploaded), every
    downloaded time directory (gzipped ASCII, kept compressed: the tools read .gz),
    log.laserbeamFoam at the case root (energy_audit reads the droplet enthalpy from it),
    the platform's other logs under cloud-logs/. Cell centres/volumes are NOT in the
    download: run  postProcess -func writeCellCentres -time 0  and  -func
    writeCellVolumes -time 0  here afterwards (printed at the end)."""
    into, bundle = Path(into), Path(bundle)
    if into.exists():
        sys.exit(f"{into} exists: refusing to overwrite (CLAUDE.md: never clobber a case)")
    into.mkdir(parents=True)
    for d in ("constant", "system", "0"):
        shutil.copytree(bundle / d, into / d)
    for f in ("PROVENANCE.txt", "SOLVER_COMMIT"):
        if (bundle / f).exists():
            shutil.copy2(bundle / f, into / f)
    times, logs = [], []
    for p in sorted(Path(staging).rglob("*")):
        if p.is_dir() and re.fullmatch(r"\d+(\.\d+)?(e-?\d+)?", p.name) and p.name != "0" \
                and "processor" not in str(p.relative_to(staging)) \
                and ((p / "T").exists() or (p / "T.gz").exists()):
            if not (into / p.name).exists():
                shutil.copytree(p, into / p.name); times.append(p.name)
        elif p.is_file() and (p.name.startswith("log.") or p.name.endswith(".log")):
            logs.append(p)
    got = False   # postProcessing/ (exacaRecorder events; user 2026-12-21): archive first, then the plain folder
    for pp in (Path(staging) / "POSTPROCESS", Path(staging) / "PLAIN"):
        if pp.is_dir() and any(q.is_file() for q in pp.rglob("*")):
            src = next((q for q in pp.rglob("postProcessing") if q.is_dir()), pp)
            n0 = sum(1 for _ in (into / "postProcessing").rglob("*")) if (into / "postProcessing").exists() else 0
            for q in sorted(src.rglob("*")):   # never let a smaller copy overwrite a larger one
                if q.is_file():
                    d = into / "postProcessing" / q.relative_to(src)
                    d.parent.mkdir(parents=True, exist_ok=True)
                    if not d.exists() or q.stat().st_size > d.stat().st_size:
                        shutil.copy2(q, d)
            got = True
            print(f"  postProcessing/ from {pp.name}: now {sum(1 for _ in (into / 'postProcessing').rglob('*'))} entries (was {n0})")
    if not got:
        print("  postProcessing/: NONE in the download (exacaRecorder events missing?)")
    # the longest log.laserbeamFoam wins (the storage root copy can be stale)
    lbf = [p for p in logs if p.name == "log.laserbeamFoam"]
    logs = [p for p in logs if p.name != "log.laserbeamFoam"] + sorted(lbf, key=lambda p: -p.stat().st_size)[:1]
    if len(lbf) > 1:
        print(f"  log.laserbeamFoam: {len(lbf)} copies, kept the largest ({max(p.stat().st_size for p in lbf)} bytes)")
    (into / "cloud-logs").mkdir()
    for p in logs:
        dest = into / "log.laserbeamFoam" if p.name == "log.laserbeamFoam" else into / "cloud-logs" / p.name
        if not dest.exists():
            shutil.copy2(p, dest)
    print(f"  unpacked into {into}: time directories {sorted(times, key=float)}")
    print(f"  log.laserbeamFoam: {'present' if (into/'log.laserbeamFoam').exists() else 'MISSING (energy_audit will count droplets as zero)'}")
    print(f"  other logs: {[p.name for p in logs if p.name != 'log.laserbeamFoam']}")
    print(f"  next (here, CPU-light):  cd {into} && postProcess -func writeCellCentres -time 0 "
          f"&& postProcess -func writeCellVolumes -time 0")
    return times


def cmd_download(folder, into, bundle, jid=None):
    t = token()
    staging = Path(tempfile.mkdtemp(prefix=f"cloudhpc-{folder}-"))
    item = api("POST", "/storage/view-by-path", {"path": folder}, t=t)
    item = item[0] if isinstance(item, list) else item
    files = api("GET", f"/storage/index/size/desc/parent_id/{item['id']}/1", t=t) or []
    base = lambda f: f.get("basename") or f.get("name", "").rsplit("/", 1)[-1]   # names carry "FOLDER/"
    wanted = [f for f in files if re.search(r"^(OPENFOAM-solution|OPENFOAM-constant|POSTPROCESS|logs)\.tar\.gz$|^log\.|\.log$",
                                            base(f))]
    # 2026-12-21 (96254): the live recorder output sits in storage as a PLAIN postProcessing/ folder,
    # and the root log.laserbeamFoam can be a stale early copy (the live log is inside logs.tar.gz).
    def walk(dir_id, rel):
        for f in api("GET", f"/storage/index/name/asc/parent_id/{dir_id}/1", t=t) or []:
            if str(f.get("type", "")).lower() in ("dir", "folder", "directory"):
                yield from walk(f["id"], rel / base(f))
            else:
                yield f, rel / base(f)
    pdir = next((f for f in files if base(f) == "postProcessing"
                 and str(f.get("type", "")).lower() in ("dir", "folder", "directory")), None)
    plain = list(walk(pdir["id"], Path("postProcessing"))) if pdir else []
    print(f"  plain postProcessing/ in storage: {len(plain)} files")
    print(f"  {folder}: {len(files)} items; fetching {[base(f) for f in wanted]}")
    if not any(base(f) == "log.laserbeamFoam" for f in wanted):
        print("  WARNING: no log.laserbeamFoam in storage -- energy_audit needs it")
    for f in wanted:
        dest = staging / base(f)
        get_file(media_link(f["id"], t), dest)
        if dest.name.endswith(".tar.gz"):
            with tarfile.open(dest) as tf:
                tf.extractall(staging / dest.name.replace(".tar.gz", ""))
    for f, rel in plain:
        dest = staging / "PLAIN" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        get_file(media_link(f["id"], t), dest)
    if jid:   # the platform's Output/Logs text, kept verbatim
        v = api("GET", f"/simulation/view/{jid}", t=t)
        for k in ("output", "logs"):
            if v.get(k):
                (staging / f"cloudhpc-{k}.log").write_text(v[k])
    unpack(staging, into, bundle)
    print(f"  staging kept at {staging}")


# ---------------------------------------------------------------- main
def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    fl = dict(x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)
    sw = {x[2:] for x in a if x.startswith("--") and "=" not in x}
    pos = [x for x in a if not x.startswith("--")]
    c = pos[0]
    if c == "catalog": cmd_catalog()
    elif c == "storage": cmd_storage(pos[1] if len(pos) > 1 else "")
    elif c == "jobs": cmd_jobs()
    elif c == "status": cmd_status(pos[1])
    elif c == "wait": cmd_wait(pos[1], int(fl.get("every", 300)))
    elif c == "estimate": cmd_estimate(pos[1], int(fl.get("cpu", 6)), float(fl.get("sps", 0.30)))
    elif c == "upload": cmd_upload(pos[1])
    elif c == "submit":
        for k in ("cpu", "ram", "script"):
            if k not in fl:
                sys.exit(f"submit needs --{k}= (no defaults on a billing call)")
        cmd_submit(pos[1], int(fl["cpu"]), fl["ram"], fl["script"], float(fl.get("sps", 0.30)),
                   "spot" not in sw, fl.get("case"), fl.get("confirm"))
    elif c == "stop": cmd_stop(pos[1], "hard" in sw)
    elif c == "sync": cmd_sync(pos[1])
    elif c == "download": cmd_download(pos[1], fl["into"], fl["bundle"], fl.get("job"))
    elif c == "unpack": unpack(pos[1], fl["into"], fl["bundle"])      # offline: an already-downloaded dir
    else:
        sys.exit(f"unknown command {c}")


if __name__ == "__main__":
    main()
