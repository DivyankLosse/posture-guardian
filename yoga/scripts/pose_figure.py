"""Generate pose illustrations from joint coordinates, in the house style
established by mountain_pose.svg and warrior_two.svg."""
from common.theme import AMBER, BORDER, INK_SOFT, PANEL
GROUND, W, H = 296, 260, 320

def svg(j, guide=None, face=True):
    """j: dict of joint -> (x, y). Torso and head in INK_SOFT, limbs in AMBER."""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Pose illustration">',
         f'  <rect width="{W}" height="{H}" fill="{PANEL}"/>',
         f'  <line x1="16" y1="{GROUND}" x2="{W-16}" y2="{GROUND}" stroke="{BORDER}" stroke-width="1.5"/>']
    if guide is not None:
        o.append(f'  <line x1="24" y1="{guide}" x2="{W-24}" y2="{guide}" stroke="{AMBER}" '
                 f'stroke-width="1" stroke-dasharray="3 6" opacity="0.55"/>')
    hx, hy = j["head"]
    o.append(f'  <g fill="none" stroke="{INK_SOFT}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">')
    o.append(f'    <circle cx="{hx}" cy="{hy}" r="16"/>')
    for a, b in (("neck", "hip"), ("head", "neck"), ("shoulderL", "shoulderR")):
        if a in j and b in j:
            o.append(f'    <line x1="{j[a][0]}" y1="{j[a][1]}" x2="{j[b][0]}" y2="{j[b][1]}"/>')
    o.append("  </g>")
    if face:
        o.append(f'  <g fill="{INK_SOFT}"><circle cx="{hx-5}" cy="{hy-2}" r="1.6"/>'
                 f'<circle cx="{hx+5}" cy="{hy-2}" r="1.6"/></g>')
    limbs = [("shoulderL","elbowL"),("elbowL","handL"),("shoulderR","elbowR"),("elbowR","handR"),
             ("hip","kneeL"),("kneeL","footL"),("hip","kneeR"),("kneeR","footR")]
    o.append(f'  <g fill="none" stroke="{AMBER}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">')
    for a, b in limbs:
        if a in j and b in j:
            o.append(f'    <line x1="{j[a][0]}" y1="{j[a][1]}" x2="{j[b][0]}" y2="{j[b][1]}"/>')
    o.append("  </g>")
    o.append(f'  <g fill="{AMBER}">')
    for k in ("elbowL","elbowR","handL","handR","kneeL","kneeR","footL","footR"):
        if k in j:
            o.append(f'    <circle cx="{j[k][0]}" cy="{j[k][1]}" r="4"/>')
    o.append("  </g>\n</svg>")
    return "\n".join(o)
