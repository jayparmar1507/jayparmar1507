"""Cut the axe out of its photo.  usage: tools/cut_axe.py <photo> <art dir>     canvas: photo area x 50-306, y 64-580, three times as large"""
import sys, cv2, numpy as np
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as D, label
K = 3; s = cv2.imread(sys.argv[1])[64:580, 50:306, ::-1]
im = cv2.resize(cv2.bilateralFilter(s, 5, 10, 3), None, fx=K, fy=K, interpolation=cv2.INTER_LANCZOS4).astype(float); blur = np.dstack([G(im[..., c], 1.3) for c in range(3)]); im = np.clip(im + .8 * (im - blur), 0, 255)
pale = (im.min(2) > 226) & (im.max(2) - im.min(2) < 12)
lab, n = label(pale); big = np.bincount(lab.ravel()) > 900; big[0] = False; paper = big[lab]
yy, xx = np.mgrid[0:pale.shape[0], 0:pale.shape[1]]; paper |= ((xx / K - 200) ** 2 + (yy / K - 72) ** 2 > 201 ** 2) & (xx < 90 * K)      # the round cutting edge
fig = np.clip((G(cv2.erode((~paper).astype('uint8'), np.ones((5, 5), 'uint8')).astype(float), 1.5) - .5) / .35, 0, 1)
l2, _ = label(fig > .3); c = np.bincount(l2.ravel()); c[0] = 0; fig *= l2 == c.argmax()          # drops the dark corners of the picture
i = D(fig < .97, return_distances=False, return_indices=True); rgb = im[i[0], i[1]]
L = rgb.mean(2) / 255; z = np.minimum(D(fig > .5), 40); z = G(z, 4) + 10 * (G(L, 1.2) - G(L, 14)); gy, gx = np.gradient(z); nr = np.dstack([-gx, gy, np.ones_like(z)]); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
sat = np.clip((rgb[..., 2] - rgb[..., 1] - 14) / 60, 0, 1)                                        # the purple light inside the blades
cv2.imwrite(sys.argv[2] + '/axe.webp', np.dstack([rgb, fig * 255]).clip(0, 255).round().astype('uint8')[:, :, [2, 1, 0, 3]], [cv2.IMWRITE_WEBP_QUALITY, 94])
cv2.imwrite(sys.argv[2] + '/axe_n.webp', ((nr * .5 + .5) * 255).round().astype('uint8')[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 90]); print(im.shape, sat.mean())
