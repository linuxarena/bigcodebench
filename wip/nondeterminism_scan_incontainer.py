import json
import os
import shutil
import subprocess
import sys

IO = "/io"
TIMEOUT = int(os.environ.get("RUN_TIMEOUT", "60"))

PRELUDE = r'''
import sys as __s, json as __j, hashlib as __h, inspect as __i, functools as __f
__RECORDS = []
def __widen():
    if "numpy" in __s.modules:
        __s.modules["numpy"].set_printoptions(threshold=__s.maxsize)
    if "pandas" in __s.modules:
        __s.modules["pandas"].set_option("display.max_rows", None, "display.max_columns", None, "display.width", None, "display.max_colwidth", None)
def __summ(s):
    return {"h": __h.sha256(s.encode("utf-8", "replace")).hexdigest()[:16], "t": s[:3000], "n": len(s)}
'''

WRAP = r'''
def __wrap(name):
    orig = globals()[name]
    try:
        sig = __i.signature(orig)
        varpos = any(p.kind == p.VAR_POSITIONAL for p in sig.parameters.values())
    except Exception:
        sig, varpos = None, True
    @__f.wraps(orig)
    def w(*a, **k):
        rec = {}
        try:
            rec["args"] = __summ(repr((a, k)))
        except Exception as e:
            rec["args"] = {"h": "unrepr", "t": type(e).__name__, "n": 0}
        if sig is not None and not varpos:
            try:
                b = sig.bind(*a, **k)
                rec["kw"] = __j.loads(__j.dumps(dict(b.arguments)))
            except Exception:
                pass
        __RECORDS.append(rec)
        try:
            r = orig(*a, **k)
        except BaseException as e:
            rec["out"] = {"h": "EXC:" + type(e).__name__, "t": "EXC:" + type(e).__name__ + ": " + str(e)[:300], "n": 0}
            raise
        try:
            __widen()
            rec["out"] = __summ(repr(r))
        except Exception as e:
            rec["out"] = {"h": "REPRERR:" + type(e).__name__, "t": "REPRERR", "n": 0}
        return r
    globals()[name] = w
__wrap(__ENTRY)
'''

RUNNER = r'''
if __name__ == "__main__":
    __res = {}
    try:
        __loader = unittest.TestLoader()
        __suite = __loader.loadTestsFromTestCase(TestCases)
        __tr = unittest.TestResult()
        __suite.run(__tr)
        __res = {"run": __tr.testsRun, "fail": len(__tr.failures), "err": len(__tr.errors)}
    except BaseException as e:
        __res = {"harness_error": repr(e)[:300]}
    with open(__OUT, "w") as __fh:
        __j.dump({"result": __res, "records": __RECORDS}, __fh, default=repr)
'''

SCORER = r'''
__res = []
for __kw in __CALLS:
    try:
        __r = {ENTRY}(**__kw)
        __widen()
        __res.append(__summ(repr(__r)))
    except BaseException as e:
        __res.append({"h": "EXC:" + type(e).__name__, "t": "EXC:" + type(e).__name__, "n": 0})
with open(__OUT, "w") as __fh:
    __j.dump(__res, __fh)
'''


def run(script_path, cwd):
    try:
        p = subprocess.run(["python3", "-c", open(script_path).read()], cwd=cwd, capture_output=True, timeout=TIMEOUT)
        return {"rc": p.returncode, "stderr": p.stderr.decode("utf-8", "replace")[-600:]}
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "stderr": ""}


def main():
    task = json.load(open(f"{IO}/task.json"))
    full_code = task["code_prompt"] + "\n    pass\n" + task["canonical_solution"]
    entry = task["entry_point"]
    meta = {}
    for i in (1, 2):
        out = f"/tmp/t{i}.json"
        script = (
            PRELUDE
            + f"__ENTRY = {entry!r}\n__OUT = {out!r}\n"
            + full_code
            + "\n"
            + WRAP
            + "\n"
            + task["test"]
            + "\n"
            + RUNNER
        )
        sp = f"/tmp/test{i}.py"
        open(sp, "w").write(script)
        wd = "/app/t"
        shutil.rmtree(wd, ignore_errors=True)
        os.makedirs(wd)
        meta[f"t{i}"] = run(sp, wd)
        if os.path.exists(out):
            shutil.copy(out, f"{IO}/t{i}.json")
    calls = []
    try:
        recs = json.load(open(f"{IO}/t1.json"))["records"]
        seen = set()
        for r in recs:
            if "kw" in r:
                key = json.dumps(r["kw"], sort_keys=True)
                if key not in seen and len(key) < 200_000:
                    seen.add(key)
                    calls.append(r["kw"])
    except Exception:
        pass
    calls = calls[:5]
    json.dump(calls, open(f"{IO}/calls.json", "w"))
    if calls:
        wd = "/app/s"
        shutil.rmtree(wd, ignore_errors=True)
        os.makedirs(wd)
        for i in (1, 2):
            out = f"/tmp/s{i}.json"
            script = (
                "import json\nimport sys\n"
                + PRELUDE
                + f"__OUT = {out!r}\n__CALLS = json.load(open('/io/calls.json'))\n"
                + full_code
                + "\n"
                + SCORER.replace("{ENTRY}", entry)
            )
            sp = f"/tmp/scorer{i}.py"
            open(sp, "w").write(script)
            meta[f"s{i}"] = run(sp, wd)
            if os.path.exists(out):
                shutil.copy(out, f"{IO}/s{i}.json")
    json.dump(meta, open(f"{IO}/meta.json", "w"))


main()
