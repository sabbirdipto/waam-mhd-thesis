"""Run a laserbeamFoam case on Modal (modal.com), resumable, with a spending cap.

  M=~/.venvs/modal/bin/modal
  $M run tools/modal_run.py::test  --case DIR                 ~1000 steps, killed once and resumed; prints s/step
  $M run --detach tools/modal_run.py::start --case DIR --cap 20    the real run (survives this PC going off)
  $M run tools/modal_run.py::status --name NAME
  $M volume get waam-runs /NAME LOCALDIR                      results

CREDENTIALS: made by `modal token new`, kept in ~/.modal.toml, never in the repo, never printed.
Uploads only: the p3f2935e2 solver binary, our 5 user libraries, and the case's constant/ system/ initial/. No PROVENANCE, no paper data.
Same OpenFOAM package as the local PC (openfoam2506 2506.260127-1, Ubuntu 22.04) and the SAME compiled solver.
INTERRUPTIONS: normal containers can be stopped at any time and are capped at 24 h. Complete saves are copied to the Volume as they
appear (marker file last); a new attempt resumes from the newest complete save and cuts ExaCA events completed after it.
CAP: container seconds are accumulated on the Volume and priced at RATE; the run stops itself at --cap dollars.
"""
import os, re, shutil, subprocess, time
from pathlib import Path
import modal

NP, CPU, MEM = 6, 6.0, 6144                              # 6 ranks = the local decomposition (6 1 1)
RATE = CPU*0.0000131 + MEM/1024*0.00000222               # $/s, modal.com/pricing read 2026-12-25 (preemptible)
UB = Path.home()/"OpenFOAM/sabbirdipto-v2506/platforms/linux64GccDPInt32Opt"
OF = "/usr/lib/openfoam/openfoam2506/etc/bashrc"
VOL = Path("/vol")

app = modal.App("waam-mhd")
vol = modal.Volume.from_name("waam-runs", create_if_missing=True)
image = modal.Image.from_registry("ubuntu:22.04", add_python="3.11")
if modal.is_local():
    image = (image.apt_install("curl", "ca-certificates", "gnupg")
        .run_commands("curl -sSf https://dl.openfoam.com/add-debian-repo.sh | bash",
                      "apt-get update && apt-get install -y openfoam2506-default=2506.260127-1 openfoam2506=2506.260127-1",
                      "useradd -m foam")                 # OpenFOAM refuses coded functionObjects as root
        .add_local_file(UB/"bin/p3f2935e2/laserbeamFoam", "/opt/lbf/bin/laserbeamFoam", copy=True)
        .add_local_dir(UB/"lib", "/opt/lbf/lib", copy=True)
        .run_commands("chmod -R a+rX /opt/lbf && chmod a+x /opt/lbf/bin/laserbeamFoam"))


def _sh(cmd, cwd, **kw):
    env = (f"source {OF} >/dev/null 2>&1; export PATH=/opt/lbf/bin:$PATH LD_LIBRARY_PATH=/opt/lbf/lib:$LD_LIBRARY_PATH "
           "OMPI_MCA_btl_vader_single_copy_mechanism=none; ")
    return subprocess.Popen(["runuser", "-u", "foam", "--", "bash", "-c", env + cmd], cwd=cwd, **kw)


def _set(cd, key, val):
    s = cd.read_text()
    s, n = re.subn(rf"^{key}\s+\S+;", f"{key} {val};", s, flags=re.M)
    assert n == 1, (key, n)
    cd.write_text(s)


def _times(d):
    return sorted((p.name for p in (d/"processor0").iterdir() if re.fullmatch(r"[0-9.]+(e-\d+)?", p.name)), key=float)


def _cut_events(work, t0):
    """Drop events completed after t0 (completion = tl + 10/cr): the resumed run records them again."""
    kept = cut = 0
    for f in (work/"postProcessing/exacaRecorder").glob("events_*.csv"):
        rows = f.read_text().splitlines()
        out = rows[:1]
        for r in rows[1:]:
            v = r.split(",")
            ok = False
            if len(v) == 7:
                try: ok = float(v[4]) + 10.0/float(v[5]) <= t0 + 1e-9
                except ValueError: pass
            if ok: out.append(r); kept += 1
            else: cut += 1
        f.write_text("\n".join(out) + "\n")
    print(f"events at resume: kept {kept}, cut {cut}", flush=True)


def _solve(name, end, cap, write_steps=0, kill_after_saves=0, max_h=23.3):
    """One attempt. Returns 'done', 'cap', 'failed', 'killed' (test) or 'time' (24 h limit near)."""
    t_begin = time.time()
    store = VOL/name
    work = Path("/tmp/work")/name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    spent_f = store/"container_seconds"
    spent0 = float(spent_f.read_text()) if spent_f.exists() else 0.0
    for d in ("constant", "system", "initial"):
        shutil.copytree(store/"input"/d, work/d)
    cd = work/"system/controlDict"
    _set(cd, "endTime", end); _set(cd, "startFrom", "latestTime")
    if write_steps:
        _set(cd, "writeControl", "timeStep"); _set(cd, "writeInterval", write_steps)

    saves = sorted((p.name for p in (store/"saves").glob("*") if (p/"COMPLETE").exists()), key=float) if (store/"saves").exists() else []
    if saves:
        t0 = saves[-1]
        shutil.copytree(store/"mesh", work, dirs_exist_ok=True)
        for i in range(NP):
            shutil.copytree(store/"saves"/t0/f"processor{i}", work/f"processor{i}"/t0)
        if (store/"saves"/t0/"postProcessing").exists():
            shutil.copytree(store/"saves"/t0/"postProcessing", work/"postProcessing")
            _cut_events(work, float(t0))
        print(f"RESUME from {t0}; ${spent0*RATE:.2f} used so far", flush=True)
    else:
        shutil.copytree(work/"initial", work/"0")
        print("START from 0", flush=True)
    subprocess.run(["chown", "-R", "foam", str(work.parent)], check=True)
    if not saves:
        for a in ("blockMesh", "setFields", "decomposePar"):
            with open(work/f"log.{a}", "w") as f:
                if _sh(a, work, stdout=f, stderr=subprocess.STDOUT).wait():
                    print((work/f"log.{a}").read_text()[-3000:]); return "failed"
        for i in range(NP):
            shutil.copytree(work/f"processor{i}/constant", store/f"mesh/processor{i}/constant", dirs_exist_ok=True)
        shutil.copytree(work/"constant/polyMesh", store/"mesh/constant/polyMesh", dirs_exist_ok=True)
        vol.commit()

    log = work/"log.laserbeamFoam"
    seg = f"log.laserbeamFoam.from{saves[-1] if saves else 0}.{int(t_begin)}"
    lf = open(log, "w")
    p = _sh(f"exec mpirun --oversubscribe --bind-to none -n {NP} laserbeamFoam -parallel", work,
            stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    (store/"logs").mkdir(exist_ok=True)
    done = set(saves); new = 0; status = None; last = 0

    def stop():
        subprocess.run(["pkill", "-9", "-u", "foam"])      # container-local: only this run's processes exist here
        p.wait()

    def sync(final=False):
        nonlocal new
        ts = [t for t in _times(work) if float(t) > 0 and t not in done]
        for t in ts:
            ds = [work/f"processor{i}"/t for i in range(NP)]
            if not all(d.exists() for d in ds): continue
            newest = max(f.stat().st_mtime for d in ds for f in d.rglob("*"))
            if not final and time.time() - newest < 20: continue   # still being written
            dst = store/"saves"/t
            shutil.rmtree(dst, ignore_errors=True)
            for i, d in enumerate(ds): shutil.copytree(d, dst/f"processor{i}")
            if (work/"postProcessing").exists(): shutil.copytree(work/"postProcessing", dst/"postProcessing")
            vol.commit(); (dst/"COMPLETE").write_text("ok"); vol.commit()
            done.add(t); new += 1
            print(f"saved t = {t}", flush=True)

    while True:
        rc = p.poll()
        ok = rc == 0 and "\nEnd\n" in log.read_text(errors="replace")[-3000:]
        sync(final=ok)
        el = time.time() - t_begin
        if rc is not None or el - last > 60:
            last = el
            shutil.copy(log, store/"logs"/seg)
            spent_f.write_text(str(spent0 + el)); vol.commit()
        if rc is not None:
            status = "done" if ok else "failed"
            if not ok: print(log.read_text(errors="replace")[-4000:], flush=True)
            break
        if kill_after_saves and new >= kill_after_saves: stop(); status = "killed"; break
        if (spent0 + el)*RATE >= cap: stop(); status = "cap"; break
        if el > max_h*3600: stop(); status = "time"; break
        time.sleep(5)
    shutil.copy(log, store/"logs"/seg)
    spent_f.write_text(str(spent0 + time.time() - t_begin))
    (store/"STATUS").write_text(status); vol.commit()
    print(f"attempt ended: {status}; total ${(spent0+time.time()-t_begin)*RATE:.2f}", flush=True)
    return status


# Interrupted containers are restarted by Modal on the same input; 'time' raises so that a retry continues the run.
@app.function(image=image, cpu=(CPU, CPU + 2), memory=(MEM, 12288), volumes={"/vol": vol}, timeout=24*3600, max_containers=1,
              retries=modal.Retries(max_retries=4, initial_delay=5.0, backoff_coefficient=1.0))
def run(name, end, cap):
    vol.reload()
    st = VOL/name/"STATUS"
    if st.exists() and st.read_text() in ("done", "cap", "failed"):
        print("already", st.read_text()); return st.read_text()
    s = _solve(name, end, cap)
    if s == "time": raise RuntimeError("24 h limit near: continue in a new attempt")
    return s


@app.function(image=image, cpu=(CPU, CPU + 2), memory=(MEM, 12288), volumes={"/vol": vol}, timeout=1800, max_containers=1)
def bench(name):
    vol.reload()
    print(subprocess.run("lscpu | grep -E 'Model name|^CPU\\(s\\)|Thread'; dpkg -l | grep 'openfoam2506:' ", shell=True, capture_output=True, text=True).stdout)
    a = _solve(name, 0.01, 1.0, write_steps=300, kill_after_saves=1)
    b = _solve(name, 0.01, 1.0, write_steps=300) if a == "killed" else "skipped"
    logs = sorted((VOL/name/"logs").glob("*"), key=lambda p: p.stat().st_mtime)
    return a, b, [p.read_text(errors="replace") for p in logs]


def _upload(case, name):
    c = Path(case)
    with vol.batch_upload() as b:                         # refuses to overwrite an existing run
        for d in ("constant", "system", "initial"):
            for f in sorted((c/d).rglob("*")):
                if f.is_file() and "polyMesh" not in f.parts:
                    b.put_file(str(f), f"/{name}/input/{f.relative_to(c)}")
    print("uploaded", name)


@app.local_entrypoint()
def test(case: str, out: str = "/tmp"):
    name = f"test-{int(time.time())}"
    _upload(case, name)
    a, b, logs = bench.remote(name)
    print("attempt 1:", a, "| attempt 2 (resumed):", b)
    for i, t in enumerate(logs):
        Path(out, f"modal_test_{i}.log").write_text(t)
        e = [float(x) for x in re.findall(r"^ExecutionTime = ([\d.]+)", t, re.M)]
        if len(e) > 50: print(f"  log {i}: {len(e)} steps, {(e[-1]-e[20])/(len(e)-21):.3f} s/step")


@app.local_entrypoint()
def start(case: str, cap: float, end: float = 2.0):
    name = Path(case).name
    _upload(case, name)
    print("call id", run.spawn(name, end, cap).object_id, f"| rate ${RATE*3600:.3f}/h | cap ${cap}")


@app.local_entrypoint()
def status(name: str):
    def rd(p):
        try: return b"".join(vol.read_file(p)).decode(errors="replace")
        except Exception: return ""
    logs = sorted((e.path for e in vol.iterdir(f"/{name}/logs")), key=lambda p: int(p.rsplit(".", 1)[1]))
    t = rd(logs[-1]); s = float(rd(f"{name}/container_seconds") or 0)
    tm = re.findall(r"^Time = (\S+)", t, re.M); e = re.findall(r"^ExecutionTime = ([\d.]+)", t, re.M)
    k = min(3000, len(e) - 1)
    print(f"{name}: status {rd(f'{name}/STATUS') or 'running'} | t {tm[-1]} | {len(logs)} attempt(s) | "
          f"{(float(e[-1])-float(e[-1-k]))/k:.3f} s/step | ${s*RATE:.2f} by our count")
