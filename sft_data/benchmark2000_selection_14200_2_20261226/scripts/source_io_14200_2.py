#!/usr/bin/env python3
"""Read raw/mask bytes from unified source descriptors (no extraction)."""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import lmdb

_ZIP_CACHE = {}
_NESTED_CACHE = {}
_LMDB_CACHE = {}
_TAR_INDEX_CACHE = {}


def read_zip_member(zip_path: str, member: str) -> bytes:
    z = _ZIP_CACHE.get(zip_path)
    if z is None:
        z = zipfile.ZipFile(zip_path)
        _ZIP_CACHE[zip_path] = z
    return z.read(member)


def read_nested_zip_member(outer: str, inner_suffix: str, member: str) -> bytes:
    key = (outer, inner_suffix)
    inner = _NESTED_CACHE.get(key)
    if inner is None:
        outer_z = _ZIP_CACHE.get(outer)
        if outer_z is None:
            outer_z = zipfile.ZipFile(outer)
            _ZIP_CACHE[outer] = outer_z
        names = [n for n in outer_z.namelist() if n.endswith(inner_suffix)]
        if len(names) != 1:
            raise FileNotFoundError(f"nested zip suffix {inner_suffix} in {outer}: {names}")
        inner = zipfile.ZipFile(io.BytesIO(outer_z.read(names[0])))
        _NESTED_CACHE[key] = inner
    return inner.read(member)


def get_tar_index(tar_path: str):
    idx = _TAR_INDEX_CACHE.get(tar_path)
    if idx is not None:
        return idx
    if not tar_path.startswith("/"):
        tar_path = str(Path("/root/autodl-tmp/innovation_project") / tar_path)
    # simple USTAR/PAX-compatible sequential header scan
    idx = {}
    import os
    size = os.path.getsize(tar_path)
    with open(tar_path, "rb") as fh:
        pos = 0
        while pos + 512 <= size:
            fh.seek(pos)
            hdr = fh.read(512)
            if len(hdr) < 512:
                break
            if hdr[:512] == b"\x00" * 512:
                # end marker; try skip to next 512 in case of padding
                pos += 512
                break
            raw_name = hdr[0:100].split(b"\x00", 1)[0].decode("utf-8", "replace")
            prefix = hdr[345:500].split(b"\x00", 1)[0].decode("utf-8", "replace")
            name = (prefix + "/" + raw_name) if prefix else raw_name
            size_field = hdr[124:136].strip(b"\x00 ")
            try:
                fsize = int(size_field or b"0", 8)
            except ValueError:
                fsize = 0
            typeflag = hdr[156:157]
            if name and typeflag not in (b"5", b"x", b"g", b"L"):
                idx[name] = {"tar": tar_path, "member": name,
                             "offset": pos + 512, "size": fsize}
            pos += 512 + ((fsize + 511) // 512) * 512
    _TAR_INDEX_CACHE[tar_path] = idx
    return idx


def read_tar_member(desc: dict) -> bytes:
    tar_path = desc["tar"]
    if not tar_path.startswith("/"):
        tar_path = str(Path("/root/autodl-tmp/innovation_project") / tar_path)
    with open(tar_path, "rb") as fh:
        fh.seek(desc["offset"])
        return fh.read(desc["size"])


def get_lmdb_env(path: str):
    env = _LMDB_CACHE.get(path)
    if env is None:
        env = lmdb.open(path, readonly=True, lock=False, readahead=False)
        _LMDB_CACHE[path] = env
    return env


def read_lmdb_key(path: str, key: str) -> bytes:
    env = get_lmdb_env(path)
    with env.begin() as txn:
        val = txn.get(key.encode("utf-8"))
    if val is None:
        raise KeyError(f"missing LMDB key {key} in {path}")
    return bytes(val)


def read_desc(desc: dict) -> bytes:
    if desc is None:
        raise ValueError("empty descriptor")
    kind = desc["kind"]
    if kind == "file":
        return Path(desc["path"]).read_bytes()
    if kind == "zip":
        return read_zip_member(desc["zip"], desc["member"])
    if kind == "nested_zip":
        return read_nested_zip_member(desc["outer"], desc["inner_suffix"], desc["member"])
    if kind == "tar":
        return read_tar_member(desc)
    if kind == "lmdb":
        return read_lmdb_key(desc["path"], desc["key"])
    raise ValueError(f"unsupported descriptor kind: {kind}")
