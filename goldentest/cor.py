"""Diferença de cor CIEDE2000 (ΔE00) entre cores no espaço Lab.

Mesma fórmula e mesmos resultados do skimage.color.deltaE_ciede2000 (kL = kC = kH = 1), escrita em NumPy
para o programa não depender do scikit-image nem do SciPy (o executável fica uns 100 MB menor).
"""
import numpy as np


def _polar(x, y):
    r, t = np.hypot(x, y), np.arctan2(y, x)
    t += np.where(t < 0.0, 2 * np.pi, 0)
    return r, t


def deltaE_ciede2000(lab1, lab2):
    lab1, lab2 = np.asarray(lab1), np.asarray(lab2)
    tipo = np.result_type(lab1.dtype, lab2.dtype, np.float32)       # como o skimage: float32 continua float32
    lab1, lab2 = lab1.astype(tipo, copy=False), lab2.astype(tipo, copy=False)
    unico = lab1.ndim == 1 and lab2.ndim == 1
    lab1, lab2 = np.atleast_2d(lab1), np.atleast_2d(lab2)
    L1, a1, b1 = np.moveaxis(lab1, -1, 0)[:3]
    L2, a2, b2 = np.moveaxis(lab2, -1, 0)[:3]

    cbar = 0.5 * (np.hypot(a1, b1) + np.hypot(a2, b2))
    c7 = cbar ** 7
    escala = 1 + 0.5 * (1 - np.sqrt(c7 / (c7 + 25 ** 7)))
    C1, h1 = _polar(a1 * escala, b1)
    C2, h2 = _polar(a2 * escala, b2)

    lbar = 0.5 * (L1 + L2)
    tmp = (lbar - 50) ** 2
    termo_L = (L2 - L1) / (1 + 0.015 * tmp / np.sqrt(20 + tmp))

    cbar = 0.5 * (C1 + C2)
    termo_C = (C2 - C1) / (1 + 0.045 * cbar)

    dif, soma, CC = h2 - h1, h1 + h2, C1 * C2
    dh = dif.copy()
    dh[dif > np.pi] -= 2 * np.pi
    dh[dif < -np.pi] += 2 * np.pi
    dh[CC == 0.0] = 0.0
    dH = 2 * np.sqrt(CC) * np.sin(dh / 2)

    hbar = soma.copy()
    m = (CC != 0.0) & (np.abs(dif) > np.pi)
    hbar[m & (soma < 2 * np.pi)] += 2 * np.pi
    hbar[m & (soma >= 2 * np.pi)] -= 2 * np.pi
    hbar[CC == 0.0] *= 2
    hbar *= 0.5

    T = (1 - 0.17 * np.cos(hbar - np.deg2rad(30)) + 0.24 * np.cos(2 * hbar)
         + 0.32 * np.cos(3 * hbar + np.deg2rad(6)) - 0.20 * np.cos(4 * hbar - np.deg2rad(63)))
    termo_H = dH / (1 + 0.015 * cbar * T)

    c7 = cbar ** 7
    rc = 2 * np.sqrt(c7 / (c7 + 25 ** 7))
    dtheta = np.deg2rad(30) * np.exp(-(((np.rad2deg(hbar) - 275) / 25) ** 2))
    termo_R = -np.sin(2 * dtheta) * rc * termo_C * termo_H

    de = np.sqrt(np.maximum(termo_L ** 2 + termo_C ** 2 + termo_H ** 2 + termo_R, 0))
    return de[0] if unico else de
