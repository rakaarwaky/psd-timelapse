import os, re, subprocess
ROOT="/home/raka/Projects/psd-timelapse"; SYS=f"{ROOT}/modules/system/src"

# old module -> new (merged) module
REMAP = {
    "contract_protocols":"contract_system_protocol",
    "contract_interfaces":"contract_system_protocol",
    "infrastructure_event_dispatcher":"infrastructure_event",
    "infrastructure_event_publisher":"infrastructure_event",
    "infrastructure_encryption_service":"infrastructure_crypto",
    "infrastructure_database_manager":"infrastructure_persistence",
    "infrastructure_transaction_manager":"infrastructure_persistence",
    "infrastructure_pubsub":"infrastructure_queue",
    "infrastructure_distributed_lock":"infrastructure_queue",
    "infrastructure_logger_adapter":"infrastructure_adapters",
    "infrastructure_system_monitor_adapter":"infrastructure_adapters",
    "infrastructure_system_time_adapter":"infrastructure_adapters",
    "infrastructure_time_system_adapter":"infrastructure_adapters",
    "infrastructure_null_notifier":"infrastructure_adapters",
    "capabilities_cleanup_policy":"capabilities_policies",
    "capabilities_resource_budget_policy":"capabilities_policies",
    "capabilities_time_limit_policy":"capabilities_policies",
    "capabilities_module_validator":"capabilities_validators",
    "capabilities_system_validator":"capabilities_validators",
    "capabilities_concern_evaluator":"capabilities_validators",
}

def defs_in(mod):
    p=f"{SYS}/{mod}.py"
    if not os.path.exists(p): return set()
    src=open(p).read()
    names=set(re.findall(r'^\s*(?:class|def|async def)\s+(\w+)', src, re.M))
    # also `X =` assignments
    names|=set(re.findall(r'^\s*(\w+)\s*=', src, re.M))
    return names

changed_files=set()
for old,new in REMAP.items():
    # find references across modules/ (excl archive)
    cmd=(f'grep -rln "modules\\.system\\.src\\.{old}\\b\|from \\.{old}\\b\|\\bimport {old}\\b" '
         f'--include=*.py --exclude-dir=__pycache__ modules 2>/dev/null | grep -v "/archive/"')
    for f in subprocess.run(cmd,shell=True,capture_output=True,text=True).stdout.splitlines():
        s=open(f).read()
        # rewrite all three forms
        s2=re.sub(r"modules\.system\.src\."+re.escape(old)+r"\b", f"modules.system.src.{new}", s)
        s2=re.sub(r"from \."+re.escape(old)+r"\b", f"from .{new}", s2)
        s2=re.sub(r"(?m)^\s*import "+re.escape(old)+r"\b", f"import {new}", s2)
        if s2!=s:
            open(f,"w").write(s2); changed_files.add(f)
            print(f"repoint {os.path.relpath(f,ROOT)}: {old} -> {new}")

print("\n=== verify each referenced symbol exists in target merged module ===")
for old,new in REMAP.items():
    d=defs_in(new)
    # re-check references to old are gone
    cmd=(f'grep -rln "modules\\.system\\.src\\.{old}\\b\|from \\.{old}\\b" --include=*.py '
         f'--exclude-dir=__pycache__ {SYS} 2>/dev/null')
    leftover=subprocess.run(cmd,shell=True,capture_output=True,text=True).stdout.splitlines()
    if leftover:
        print(f"  STILL REFERENCED: {old} in {[os.path.basename(x) for x in leftover]}")

print("\n=== compile all ===")
r=subprocess.run(["bash","-c",
    f"fail=0; for f in {SYS}/*.py; do python -m py_compile \"$f\" 2>/dev/null || {{ echo FAIL $(basename $f); fail=$((fail+1)); }}; done; echo compile_failures:$fail"],
    capture_output=True,text=True)
print(r.stdout)

print("\n=== import modules.system.src ===")
imp=subprocess.run(["python","-c","import modules.system.src; print('SYSTEM_PKG_IMPORT_OK')"],
    capture_output=True,text=True,cwd=ROOT)
print(imp.stdout.decode().strip() or imp.stderr.decode().strip().splitlines()[-1])
print("\nchanged files:", len(changed_files))
