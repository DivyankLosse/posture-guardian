"""Cut the instructor out of a flat-background source.
usage: cutout.py name [name...]   source/<name>.png -> cutouts/<name>.png
Alpha comes from rembg; edge colours are then un-mixed from the known background so no pale halo remains."""
import subprocess, sys, tempfile, pathlib
import cv2, numpy as np
here = pathlib.Path(__file__).parent
(here/'cutouts').mkdir(exist_ok=True)
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
def largest(mask):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    return lab == 1 + np.argmax(stats[1:, 4])
for name in sys.argv[1:]:
    src = here/'source'/f'{name}.png'
    with tempfile.TemporaryDirectory() as t:
        m = pathlib.Path(t)/'m.png'
        subprocess.run(['rembg','i','-m','isnet-general-use','-om',str(src),str(m)], check=True, capture_output=True)
        rough = cv2.imread(str(m), 0)
    img = cv2.imread(str(src)).astype(np.float32)
    rough = cv2.resize(rough, (img.shape[1], img.shape[0]))
    body = largest(rough > 100).astype(np.uint8)
    near = cv2.dilate(body, k(9))
    far = (cv2.dilate(body, k(16)) == 0).astype(np.float32)
    w = cv2.GaussianBlur(far, (0, 0), 60) + 1e-4
    bg = cv2.GaussianBlur(img*far[..., None], (0, 0), 60) / w[..., None]
    li = cv2.cvtColor(img/255, cv2.COLOR_BGR2LAB); lb = cv2.cvtColor(bg/255, cv2.COLOR_BGR2LAB)
    d = np.linalg.norm(li-lb, axis=2)
    core = cv2.erode(body, k(7))
    a = np.clip((d-5)/25, 0, 1) * near
    # painted ground shadow is neutral grey, unlike anything at the figure's edge
    chroma = np.linalg.norm(li[..., 1:]-lb[..., 1:], axis=2)
    a[(chroma < 7) & (li[..., 0] > 45)] = 0
    a[core > 0] = 1
    # background showing through gaps between curls, only close to the outline
    rim = (body > 0) & (cv2.erode(body, k(30)) == 0)
    gap = cv2.dilate((rim & (d < 9)).astype(np.uint8), k(2)) > 0
    a[gap] = np.clip((d[gap]-9)/22, 0, 1)
    a[~largest(a > .05)] = 0
    a = np.clip((cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.1)-.45)/.5, 0, 1)
    fg = np.clip((img-(1-a[..., None])*bg)/np.maximum(a[..., None], .08), 0, 255)
    solid = (a > .97).astype(np.float32)
    sw = cv2.GaussianBlur(solid, (0, 0), 2.5)+1e-4
    spread = cv2.GaussianBlur(fg*solid[..., None], (0, 0), 2.5)/sw[..., None]
    mix = np.clip((a-.25)/.6, 0, 1)[..., None]
    fg = fg*mix+spread*(1-mix)
    out = np.dstack([fg, a*255]).round().clip(0, 255).astype(np.uint8)
    ys, xs = np.where(a > .02); p = 24
    out = out[max(0, ys.min()-p):ys.max()+p, max(0, xs.min()-p):xs.max()+p]
    cv2.imwrite(str(here/'cutouts'/f'{name}.png'), out)
    print(name, out.shape[1], out.shape[0])
