#!/usr/bin/env python3
"""Build the Gemini Web profile from the same candidate as the ChatGPT plugin.

Static import analysis is a packaging restriction, not a sandbox or host test.
Network-dependent Python is retained in the upstream source/ChatGPT profile.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from build_plugin_bundle import (ROOT, FIXED_TIME, NESTED_MANIFEST, PACKAGE_PREFIX,
                                 PLUGIN_NAME, digest, source_payload, verify_package as verify_plugin)
from build_skill_bundle import source_provenance
from bundle_dependency_audit import audit
from version_info import read_version

MANIFEST = "GEMINI_BUNDLE_MANIFEST.json"
NETWORK = {"urllib.request", "http.client", "http.server", "socket", "ssl",
           "requests", "httpx", "aiohttp", "urllib3", "ftplib", "smtplib", "websocket",
           "websockets", "paramiko", "telnetlib", "xmlrpc.client"}

def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()

def exclusions(source):
    imports = {}
    for path, data in source.items():
        if not path.startswith("scripts/") or not path.endswith(".py"):
            continue
        tree = ast.parse(data, filename=path)
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module)
                names.update(node.module + "." + a.name for a in node.names)
        imports[path] = names
    blocked = {p for p, names in imports.items()
               if any(n == net or n.startswith(net + ".") for n in names for net in NETWORK)}
    while True:
        modules = {PurePosixPath(p).stem for p in blocked}
        expanded = blocked | {p for p, names in imports.items()
                              if any(n.split(".")[0] in modules for n in names)}
        if expanded == blocked:
            break
        blocked = expanded
    return {p: ("CHATGPT_PRESENTATION" if p.startswith("agents/") else
                "TEST_ONLY" if p.startswith("scripts/test_") else "NETWORK_IMPORT_CLOSURE")
            for p in sorted(source) if p.startswith("agents/") or p.startswith("scripts/test_") or p in blocked}

def runtime_manifest(source, version, provenance):
    return {"schema_version": 2, "version": version, "entrypoint": "SKILL.md",
            "publication_verified": False, "scientific_quality_validated": False,
            "installed_dependency_closure_checked": True, **provenance,
            "files": {p: digest(data) for p, data in sorted(source.items())}}

def package(root, dest):
    root = root.resolve()
    version = read_version(root)
    if dest.name != f"MeuArtigoGemini-v{version}.zip":
        raise ValueError("GEMINI_PACKAGE_NAME_MISMATCH")
    shared = source_payload(root)
    omit = exclusions(shared)
    payload = {p: data for p, data in shared.items() if p not in omit}
    closure = audit(payload, local_source_modules={PurePosixPath(p).stem for p in shared if p.startswith("scripts/")})
    if closure["errors"]:
        raise ValueError("GEMINI_DEPENDENCY_CLOSURE_FAILED: " + "; ".join(closure["errors"]))
    provenance = source_provenance(root, [root / p for p in shared])
    nested = runtime_manifest(payload, version, provenance)
    payload[NESTED_MANIFEST] = encode(nested)
    manifest = {"schema_version": 2, "distribution_type": "GEMINI_SKILL_ZIP",
                "entrypoint": "SKILL.md", "version": version, **provenance,
                "publication_verified": False, "host_acceptance_verified": False,
                "scientific_quality_validated": False, "contains_third_party_full_text": False,
                "excluded_source_files": omit,
                "source_files": {p: digest(data) for p, data in sorted(shared.items())},
                "files": {p: digest(data) for p, data in sorted(payload.items())}}
    payload[MANIFEST] = encode(manifest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(dest, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for p, data in sorted(payload.items()):
            info = ZipInfo(p, FIXED_TIME)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    verify_package(dest)
    (dest.parent / "GEMINI_SHA256SUMS.txt").write_text(f"{digest(dest.read_bytes())}  {dest.name}\n")
    return manifest

def verify_package(path):
    with ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        if (len(names) != len(set(names)) or len(names) > 3000 or
            sum(i.file_size for i in infos) > 100_000_000 or
            any(i.is_dir() or i.flag_bits & 1 or (i.external_attr >> 16) & 0o170000 == 0o120000
                or i.filename.startswith("/") or "\\" in i.filename or
                any(x in {"", ".", ".."} for x in i.filename.split("/")) or
                i.filename.lower().endswith((".pdf", ".xlsx", ".zip")) for i in infos)):
            raise ValueError("UNSAFE_GEMINI_ARCHIVE")
        m = json.loads(z.read(MANIFEST))
        payload = {p: z.read(p) for p in names if p != MANIFEST}
        if (m.get("schema_version") != 2 or m.get("distribution_type") != "GEMINI_SKILL_ZIP"
            or m.get("entrypoint") != "SKILL.md" or
            any(m.get(k) is not False for k in ("publication_verified", "host_acceptance_verified",
                                                "scientific_quality_validated", "contains_third_party_full_text"))
            or m["files"] != {p: digest(data) for p, data in payload.items()}):
            raise ValueError("GEMINI_MANIFEST_OR_HASH_MISMATCH")
        nested = json.loads(payload.pop(NESTED_MANIFEST))
        provenance = {k: m[k] for k in ("build_source_commit", "source_verification")}
        if nested != runtime_manifest(payload, m["version"], provenance):
            raise ValueError("GEMINI_RUNTIME_MANIFEST_MISMATCH")
        if payload["VERSION"].decode().strip() != m["version"] or not payload["SKILL.md"].startswith(b"---\nname: meu-artigo\n"):
            raise ValueError("GEMINI_ENTRYPOINT_IDENTITY_MISMATCH")
        if (exclusions(payload) or set(m["source_files"]) != set(payload) | set(m["excluded_source_files"])
            or set(payload) & set(m["excluded_source_files"])
            or any(m["source_files"][p] != digest(data) for p, data in payload.items())
            or audit(payload, local_source_modules={PurePosixPath(p).stem for p in m["source_files"] if p.startswith("scripts/")})["errors"]):
            raise ValueError("GEMINI_PROFILE_OR_CLOSURE_MISMATCH")
        return m

def verify_pair(plugin, gemini):
    p = verify_plugin(plugin)
    g = verify_package(gemini)
    prefix = PACKAGE_PREFIX + f"skills/{PLUGIN_NAME}/"
    with ZipFile(plugin) as z:
        full = {n.removeprefix(prefix): z.read(n) for n in z.namelist()
                if n.startswith(prefix) and n != prefix + NESTED_MANIFEST}
    if (g["source_files"] != {k: digest(v) for k, v in full.items()}
        or g["excluded_source_files"] != exclusions(full)
        or any(p[k] != g[k] for k in ("version", "build_source_commit", "source_verification"))):
        raise ValueError("CROSS_HOST_SOURCE_PARITY_FAILED")
    return {"status": "PASS", "version": g["version"], "build_source_commit": g["build_source_commit"],
            "identical_shared_files": len(full) - len(g["excluded_source_files"]),
            "excluded_files": g["excluded_source_files"], "host_acceptance_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--compare-plugin", type=Path)
    args = parser.parse_args()
    destination = args.verify or args.out or args.repo / "dist" / f"MeuArtigoGemini-v{read_version(args.repo)}.zip"
    data = verify_package(destination) if args.verify else package(args.repo, destination)
    print(json.dumps(verify_pair(args.compare_plugin, destination) if args.compare_plugin else
                     {k: v for k, v in data.items() if k not in {"files", "source_files"}}, indent=2))
