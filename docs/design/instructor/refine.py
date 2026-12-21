"""Second pass on cutouts/: removes the painted grey outline that sits outside pale parts (cuff, cushion),
and the ragged shadow left under the seated figure. Reads and rewrites cutouts/<name>.png, then web/<name>.webp.
usage: refine.py name [name...]   run once, after cutout.py"""
import sys, pathlib
import cv2, numpy as np
here = pathlib.Path(__file__).parent
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
for name in sys.argv[1:]:
    f = here/'cutouts'/f'{name}.png'
    im = cv2.imread(str(f), -1); a = im[..., 3].astype(np.float32)/255
    u = max(im.shape[:2])/1600
    r = lambda v: max(1, round(v*u))
    lab = cv2.cvtColor(im[..., :3].astype(np.float32)/255, cv2.COLOR_BGR2LAB)
    L, c = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
    pale = ((L > 80) & (lab[..., 2] > 5) & (c < 24) & (a > .9)).astype(np.uint8)
    pale = cv2.morphologyEx(pale, cv2.MORPH_OPEN, k(r(5)))
    near = cv2.dilate(pale, k(r(13))) > 0
    edge = cv2.erode((a > .5).astype(np.uint8), k(r(5))) == 0
    foot = cv2.erode((a > .5).astype(np.uint8), k(r(13))) == 0
    rim = near & edge & (L < 80) & (c < 26) & (lab[..., 2] > -1)
    if name == 'meditate':
        low = np.arange(im.shape[0])[:, None] > im.shape[0]*.8
        rim |= low & foot & (c < 13) & (L < 70) & (lab[..., 1] < 8)
    # only what touches the outside; shading inside the cuff stays
    grow = (a < .5).astype(np.uint8)
    for _ in range(r(14)):
        grow = (((cv2.dilate(grow, k(1)) > 0) & rim) | (a < .5)).astype(np.uint8)
    rim = ((grow > 0) & (a >= .02) & rim).astype(np.uint8)
    keep = np.where(rim > 0, 0, a)
    n, lb, st, _ = cv2.connectedComponentsWithStats((keep > .3).astype(np.uint8))
    body = cv2.dilate((lb == 1+np.argmax(st[1:, 4])).astype(np.uint8), k(1))
    keep = keep*body
    soft = cv2.GaussianBlur(keep, (0, 0), 1.2)
    touched = cv2.dilate(rim, k(3)) > 0
    keep[touched] = np.minimum(keep, np.clip((soft-.4)/.5, 0, 1))[touched]
    im[..., 3] = (keep*255).round().astype(np.uint8)
    cv2.imwrite(str(f), im)
    w = here/'web'/f'{name}.webp'
    h0, w0 = cv2.imread(str(w), -1).shape[:2]
    cv2.imwrite(str(w), cv2.resize(im, (w0, h0), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 88])
    print(name, 'rim px', int(rim.sum()), 'web', w0, h0, w.stat().st_size)
