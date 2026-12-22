"""Style B: the same geometry as style A, with soft form shading, rim light and grain."""
import re, pathlib
h = pathlib.Path(__file__).parent; src = (h.parent / "round-2/src/warrior.svgfrag").read_text()
BASE = {"#B5522F", "#4A2758", "#A96B48", "#F6E9D2"}; parts = []; tail = []; seen_hair = False
for line in src.split("\n"):
    m = re.match(r'<path d="([^"]+)" fill="(#\w+)"( opacity="[^"]+")?/>$', line)
    if m and (m[2] in BASE or (m[2] == "#854C31" and m[1].startswith(("M-13 -182", "M-12 -186")))) and not m[1].startswith("M-13 -180"): parts.append([m[1], m[2], [], ""])
    elif m: parts[-1][2].append((m[1], m[2]))
    else: parts.append([None, None, [], line])
def edge(i, d, dx, dy, colour, op, blur):
    # the sliver left when the shape is shifted: light falls on one side only, shade on the other
    k = f"e{i}{blur}"
    return (f'<mask id="{k}" maskUnits="userSpaceOnUse" x="-260" y="-275" width="520" height="490"><rect x="-260" y="-275" width="520" height="490" fill="#fff"/>'
            f'<path d="{d}" transform="translate({dx} {dy})" fill="#000" filter="url(#{blur})"/></mask><path d="{d}" fill="{colour}" opacity="{op}" mask="url(#{k})"/>')
o = []
for i, (d, f, sh, raw) in enumerate(parts):
    if d is None: o.append(raw.replace('<g fill="#231418">', '<g fill="#2A181C" filter="url(#hair)">')); continue
    o.append(f'<clipPath id="q{i}"><path d="{d}"/></clipPath><path d="{d}" fill="{f}"/><g clip-path="url(#q{i})">'
             + '<g filter="url(#s7)">' + "".join(f'<path d="{a}" fill="{b}"/>' for a, b in sh) + '</g>'
             + edge(i, d, -7, -8, "#1D0B18", .42, "s6") + edge(i, d, 3, 4, "#FFD9A6", .5, "s3") + '</g>')
fig = "\n".join(o)
bg = '''<defs><filter id="s3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.6"/></filter><filter id="s6" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter><filter id="s7" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5"/></filter><filter id="b20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"/></filter>
<filter id="hair"><feGaussianBlur in="SourceAlpha" stdDeviation="3" result="a"/><feSpecularLighting in="a" surfaceScale="4" specularConstant=".22" specularExponent="14" lighting-color="#E0A070" result="l"><feDistantLight azimuth="225" elevation="42"/></feSpecularLighting><feComposite in="l" in2="SourceAlpha" operator="in" result="m"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="m"/></feMerge></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .35  0 0 0 0 .22  0 0 0 0 .2  0 0 0 .55 -.16"/></filter>
<linearGradient id="bg" x2=".6" y2="1"><stop offset="0" stop-color="#F9E6C8"/><stop offset=".6" stop-color="#E9C6A4"/><stop offset="1" stop-color="#C79A86"/></linearGradient></defs>
<rect x="-260" y="-275" width="520" height="490" fill="url(#bg)"/><circle cx="70" cy="-95" r="112" fill="#FCE9BC" filter="url(#b20)"/><path d="M-260 120Q-60 70 90 104T260 84V215H-260Z" fill="#9C9A78" filter="url(#s7)"/><path d="M-260 168Q0 140 260 166V215H-260Z" fill="#7F8462" filter="url(#s3)"/><ellipse cx="10" cy="188" rx="205" ry="9" fill="#3B2A2E" opacity=".5" filter="url(#s6)"/>'''
(h / "b-soft.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-260 -275 520 490" width="1040" height="980">{bg}{fig}<rect x="-260" y="-275" width="520" height="490" filter="url(#grain)" opacity=".5"/></svg>')
a = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-260 -275 520 490" width="1040" height="980"><rect x="-260" y="-275" width="520" height="490" fill="#C3C9AB"/><circle cx="70" cy="-95" r="112" fill="#F6DFA6"/><path d="M-260 120Q-60 70 90 104T260 84V215H-260Z" fill="#8F9C72"/><ellipse cx="10" cy="188" rx="215" ry="9" fill="#2b331f" opacity=".28"/>{src}</svg>'
(h / "a-vector.svg").write_text(a)
