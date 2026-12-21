"""Gives the launcher the app's own icon and name. usage: brand.py launcher.exe icon.ico out.exe Name version"""
import struct
import sys

import lief

source, icon, out, name, version = sys.argv[1:]
pe = lief.PE.parse(source)
raw = open(icon, "rb").read()
count = struct.unpack_from("<H", raw, 4)[0]
entries = [struct.unpack_from("<BBBBHHII", raw, 6 + 16 * i) for i in range(count)]


def put(kind, items):
    """Replaces every resource of one kind."""
    root = pe.resources
    for child in list(root.childs):
        if child.id == kind:
            root.delete_child(child)
    top = root.add_child(lief.PE.ResourceDirectory(kind))
    for number, data in items:
        leaf = lief.PE.ResourceData(list(data), 0)
        leaf.id = 1033
        top.add_child(lief.PE.ResourceDirectory(number)).add_child(leaf)


def padded(data, start=0):
    return data + b"\0" * (-(start + len(data)) % 4)


def block(key, value=b"", text=False, children=b""):
    """One node of a version resource: lengths, key and value, each padded to four bytes."""
    body = padded(key.encode("utf-16le") + b"\0\0", 6) + value
    if children:
        body = padded(body, 6) + children
    return struct.pack("<HHH", 6 + len(body), len(value) // 2 if text else len(value), int(text)) + body


put(3, [(i + 1, raw[e[7]:e[7] + e[6]]) for i, e in enumerate(entries)])
put(14, [(1, struct.pack("<HHH", 0, 1, count) + b"".join(struct.pack("<BBBBHHIH", *e[:7], i + 1) for i, e in enumerate(entries)))])
a, b, c = map(int, version.split("."))
fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, a << 16 | b, c << 16, a << 16 | b, c << 16, 0x3F, 0, 0x40004, 1, 0, 0, 0)
facts = {"FileDescription": name, "ProductName": name, "FileVersion": version, "ProductVersion": version, "OriginalFilename": f"{name}.exe"}
table = block("040904B0", text=True, children=b"".join(padded(block(k, v.encode("utf-16le") + b"\0\0", True)) for k, v in facts.items()))
known = block("VarFileInfo", text=True, children=block("Translation", struct.pack("<HH", 0x409, 0x4B0)))
put(16, [(1, block("VS_VERSION_INFO", fixed, children=padded(block("StringFileInfo", text=True, children=table)) + known))])

settings = lief.PE.Builder.config_t()
settings.resources = True
pe.write(out, settings)
done = lief.PE.parse(out).resources_manager
assert done.has_icons and done.has_manifest and done.has_version and len(list(done.icons)) == count
