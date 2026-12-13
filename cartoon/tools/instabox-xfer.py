#!/usr/bin/env python3
"""Chunked base64 transfer to/from InstaBox via exec API (same auth as helper)."""
import base64, json, sys, time, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

MID = "m_agrg5zlhshwe7gyhiagztvb7oq"
BASE = "https://api.instabox.sh"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

def exec_cmd(cmd, timeout=120):
    data = json.dumps({"cmd": cmd}).encode()
    req = urllib.request.Request(BASE + f"/v1/machines/{MID}/exec", data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    add_surrogate_to_request(req, "custom.instabox", allowed_hosts=["api.instabox.sh"])
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as resp:
        return read_json_response(resp)

def upload(local, remote_b64, chunk=512*1024):
    raw = open(local, "rb").read()
    b64 = base64.b64encode(raw).decode()
    print(f"upload {local} {len(raw)}B b64={len(b64)} chunk={chunk}", flush=True)
    r = exec_cmd(f"rm -f {remote_b64} && touch {remote_b64} && echo ready")
    assert r.get("exitCode") == 0, r
    t0 = time.time()
    n = (len(b64) + chunk - 1) // chunk
    for i in range(n):
        part = b64[i*chunk:(i+1)*chunk]
        tc = time.time()
        r = exec_cmd(f"printf '%s' '{part}' >> {remote_b64}")
        assert r.get("exitCode") == 0, (i, r)
        print(f"  chunk {i+1}/{n} {time.time()-tc:.1f}s elapsed {time.time()-t0:.0f}s", flush=True)
    print(f"upload done in {time.time()-t0:.0f}s", flush=True)

def download(remote, local, chunk_bytes=384*1024):
    r = exec_cmd(f"stat -c %s {remote}")
    assert r.get("exitCode") == 0, r
    size = int(r["stdout"].strip())
    print(f"download {remote} {size}B chunk={chunk_bytes}", flush=True)
    t0 = time.time(); out = b""
    off = 0
    while off < size:
        cnt = min(chunk_bytes, size - off)
        tc = time.time()
        r = exec_cmd(f"dd if={remote} bs=1 skip={off} count={cnt} 2>/dev/null | base64 -w0")
        assert r.get("exitCode") == 0, (off, r.get("stderr"))
        got = base64.b64decode(r["stdout"].strip())
        assert len(got) == cnt, (off, len(got), cnt, r.get("truncated"))
        out += got; off += cnt
        print(f"  {off}/{size} {time.time()-tc:.1f}s elapsed {time.time()-t0:.0f}s", flush=True)
    open(local, "wb").write(out)
    print(f"download done {len(out)}B in {time.time()-t0:.0f}s -> {local}", flush=True)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "exec":
        print(json.dumps(exec_cmd(sys.argv[2]))[:4000])
    elif mode == "upload":
        upload(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 512*1024)
    elif mode == "download":
        download(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 384*1024)
    elif mode == "stdout-test":
        n = int(sys.argv[2])
        t0 = time.time()
        r = exec_cmd(f"head -c {n} /dev/zero | base64 -w0")
        print(f"asked b64 of {n}B, stdout len={len(r.get('stdout',''))} truncated={r.get('truncated')} exit={r.get('exitCode')} {time.time()-t0:.1f}s")

def upload_par(local, remote_dir, chunk=49152, conc=8):
    from concurrent.futures import ThreadPoolExecutor
    raw = open(local, "rb").read()
    b64 = base64.b64encode(raw).decode()
    parts = [b64[i:i+chunk] for i in range(0, len(b64), chunk)]
    print(f"upload_par {local} {len(raw)}B parts={len(parts)} conc={conc}", flush=True)
    r = exec_cmd(f"rm -rf {remote_dir} && mkdir -p {remote_dir} && echo ready")
    assert r.get("exitCode") == 0, r
    done = [0]; t0 = time.time()
    def one(i):
        for attempt in range(3):
            try:
                r = exec_cmd(f"printf '%s' '{parts[i]}' > {remote_dir}/p{i:04d}")
                assert r.get("exitCode") == 0, r
                break
            except Exception as e:
                if attempt == 2: raise
                time.sleep(2)
        done[0] += 1
        if done[0] % 20 == 0 or done[0] == len(parts):
            print(f"  {done[0]}/{len(parts)} elapsed {time.time()-t0:.0f}s", flush=True)
    with ThreadPoolExecutor(max_workers=conc) as ex:
        list(ex.map(one, range(len(parts))))
    print(f"upload_par done in {time.time()-t0:.0f}s", flush=True)

def download_par(remote, local, chunk_bytes=768000, conc=8):
    from concurrent.futures import ThreadPoolExecutor
    r = exec_cmd(f"stat -c %s {remote}")
    size = int(r["stdout"].strip())
    n = (size + chunk_bytes - 1) // chunk_bytes
    print(f"download_par {remote} {size}B chunks={n} conc={conc}", flush=True)
    parts = [None] * n; done = [0]; t0 = time.time()
    def one(i):
        off = i * chunk_bytes; cnt = min(chunk_bytes, size - off)
        for attempt in range(3):
            try:
                r = exec_cmd(f"dd if={remote} bs=1 skip={off} count={cnt} 2>/dev/null | base64 -w0")
                got = base64.b64decode(r["stdout"].strip())
                assert len(got) == cnt and not r.get("truncated"), (i, len(got), cnt, r.get("truncated"))
                break
            except Exception:
                if attempt == 2: raise
                time.sleep(2)
        parts[i] = got; done[0] += 1
        if done[0] % 20 == 0 or done[0] == n:
            print(f"  {done[0]}/{n} elapsed {time.time()-t0:.0f}s", flush=True)
    with ThreadPoolExecutor(max_workers=conc) as ex:
        list(ex.map(one, range(n)))
    open(local, "wb").write(b"".join(parts))
    print(f"download_par done in {time.time()-t0:.0f}s -> {local}", flush=True)
