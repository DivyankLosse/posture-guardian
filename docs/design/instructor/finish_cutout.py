"""Prepare art that already arrives transparent.
usage: finish_cutout.py name [name...]   source/<name>.png -> cutouts/<name>.png, web/<name>.webp
Keeps the largest shape, makes its inside fully opaque and leaves the soft edge as painted."""
import pathlib, sys
import cv2, numpy as np
here = pathlib.Path(__file__).parent
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
for name in sys.argv[1:]:
    img = cv2.imread(str(here/'source'/f'{name}.png'), cv2.IMREAD_UNCHANGED)
    a = img[..., 3].astype(np.float32)
    _, lab, st, _ = cv2.connectedComponentsWithStats((a > 8).astype(np.uint8))
    a[lab != 1 + np.argmax(st[1:, 4])] = 0
    inside = cv2.erode((a > 200).astype(np.uint8), k(3)) > 0
    print(name, 'inside alpha before: lowest', a[inside].min(), 'median', np.median(a[inside]))
    a = np.clip(a * 255 / np.median(a[inside]), 0, 255)
    a[inside] = 255
    img[..., 3] = a.round().astype(np.uint8)
    ys, xs = np.where(a > 4); p = 12
    img = img[max(0, ys.min()-p):ys.max()+p, max(0, xs.min()-p):xs.max()+p]
    cv2.imwrite(str(here/'cutouts'/f'{name}.png'), img)
    h = min(1200, img.shape[0]); w = round(img.shape[1]*h/img.shape[0])
    cv2.imwrite(str(here/'web'/f'{name}.webp'), cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 90])
    print('  ', img.shape[1], img.shape[0], 'now solid', (img[..., 3] == 255).mean().round(3))
