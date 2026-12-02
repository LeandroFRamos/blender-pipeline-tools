# Escada de incendio, caixa d'agua, ar-condicionado, antena, outdoor, claraboia (atlas T_Telhado).
import math
from geo import tr, roty, rotz

P, G, GV = "PINTADO", "GRADE", "GALV"


# ------------------------------------------------------------------ escada de incendio
# Pivo no plano da parede, na base do andar (mesmo transform do modulo de fachada daquele andar).
# Patamar com o piso em z = 0, de X 0,08 a 1,28, Y -1,8 a +1,8. A escada sobe de Y -1,1 (z 0)
# ate Y +1,45 (z 3,5) e chega pela abertura do patamar de cima.
def _gp(ya, yb, xa, xb):
    return ((ya + 1.8) / 3.6, (1.28 - xb) / 1.2, (yb + 1.8) / 3.6, (1.28 - xa) / 1.2)

def _patamar(m, lod, abertura=True):
    decks = [(0.08, 0.65, -1.8, 1.8)]
    decks += [(0.65, 1.25, -1.8, 0.10), (0.65, 1.25, 1.45, 1.8)] if abertura else [(0.65, 1.25, -1.8, 1.8)]
    for xa, xb, ya, yb in decks:
        p = _gp(ya, yb, xa, xb)
        m.box((xa, ya, -0.04), (xb, yb, 0.0), P, faces={'+Z': G, '-Z': G}, parts={'+Z': p, '-Z': p},
              skip=('-X',) if xa < 0.1 else ('+X',) if xb > 1.2 else ())
    m.box((1.24, -1.8, -0.14), (1.28, 1.8, 0.0), P)
    if lod < 2:
        m.box((0.08, -1.8, -0.14), (1.24, -1.76, -0.04), P, skip=('+Z', '+X', '-X'))
        m.box((0.08, 1.76, -0.14), (1.24, 1.8, -0.04), P, skip=('+Z', '+X', '-X'))
        m.box((0.0, -1.8, -0.12), (0.08, 1.8, 0.0), P, skip=('-X',))
        for y in (-1.6, 1.6):
            m.bar((1.22, y, -0.12), (0.02, y, -0.95), 0.05, 0.05, P)
    # guarda-corpo
    H = 1.0
    for y in (-1.8, -0.6, 0.6, 1.8):
        m.box((1.235, y - 0.02, 0), (1.275, y + 0.02, H), P, skip=('-Z',))
    for y in (-1.8, 1.8):
        m.box((0.08, y - 0.02, 0), (0.12, y + 0.02, H), P, skip=('-Z', '-X'))
    m.box((1.235, -1.82, H - 0.04), (1.275, 1.82, H), P)
    for y in (-1.8, 1.8):
        m.box((0.08, y - 0.02, H - 0.04), (1.235, y + 0.02, H), P, skip=('-X', '+X'))
    if lod < 2:
        m.box((1.24, -1.8, 0.48), (1.27, 1.8, 0.51), P, skip=('-Y', '+Y'))
        for y in (-1.8, 1.8):
            m.box((0.12, y - 0.015, 0.48), (1.235, y + 0.015, 0.51), P, skip=('-X', '+X'))
    if lod < 2:
        passo = 0.3 if lod == 0 else 0.6
        n = int(3.6 / passo)
        for i in range(1, n):
            y = -1.8 + i * passo
            if any(abs(y - q) < 0.05 for q in (-0.6, 0.6)):
                continue
            m.bar((1.255, y, 0.0), (1.255, y, H - 0.04), 0.016, 0.016, P, skip_ends=True)
        for y in (-1.8, 1.8):
            x = 0.12 + passo
            while x < 1.2:
                m.bar((x, y, 0.0), (x, y, H - 0.04), 0.016, 0.016, P, skip_ends=True)
                x += passo

def _lance(m, lod, ya=-1.1, yb=1.45, H=3.5, n=14):
    for x in (0.685, 1.195):
        m.bar((x, ya, -0.06), (x, yb, H - 0.06), 0.02, 0.2, P)
    for i in range(1, n):
        z = i * H / n; y = ya + (yb - ya) * i / n
        sk = ('-Z', '+X', '-X') if lod == 1 else ('-Z', '+X', '-X', '+Y', '-Y') if lod == 2 else ()
        m.box((0.695, y - 0.10, z - 0.03), (1.185, y + 0.10, z), P, faces={'+Z': G},
              parts={'+Z': (0.3, 0.3, 0.356, 0.7)}, skip=sk)
    for x in ((1.215, 0.665) if lod < 2 else (1.215,)):
        m.bar((x, ya, 0.92), (x, yb, H + 0.92), 0.035, 0.035, P)
        m.box((x - 0.018, ya - 0.018, 0), (x + 0.018, ya + 0.018, 0.92), P, skip=('-Z',))

def _escadinha(m, lod, trilhos, y0, y1, degraus):
    for y in (y0, y1):
        m.tube([(p[0], y, p[1]) for p in trilhos], 0.022, 4, P)
    for (x, z) in degraus:
        m.bar((x, y0, z), (x, y1, z), 0.022, 0.022, P, skip_ends=True)

def build_EscadaAndar(m, lod):
    _patamar(m, lod, abertura=True)
    _lance(m, lod)

def build_EscadaTopo(m, lod):
    """Ultimo patamar + escada de marinheiro ate o telhado (passa por cima da platibanda de 1,3 m)."""
    _patamar(m, lod, abertura=True)
    tr_ = [(0.18, 0.0), (0.18, 5.45), (0.10, 5.68), (-0.10, 5.76), (-0.35, 5.68), (-0.53, 5.45), (-0.55, 3.5)]
    passo = 0.3 if lod == 0 else 0.6
    deg = [(0.18, z) for z in [0.3 + passo * i for i in range(int(5.1 / passo) + 1)] if z <= 5.4]
    deg += [(-0.545, z) for z in (3.8, 4.1, 4.4, 4.7, 5.0, 5.3)[::(1 if lod == 0 else 2)]]
    if lod == 2:
        deg = deg[::2]
    _escadinha(m, lod, tr_, -1.72, -1.32, deg)
    if lod < 2:
        for z in (1.2, 3.0):
            for y in (-1.72, -1.32):
                m.bar((0.18, y, z), (0.0, y, z), 0.04, 0.012, P, skip_ends=True)

def build_EscadaBase(m, lod):
    """Escada de baixar (abaixada), presa no 1o patamar. Mesmo transform do modulo do terreo:
    vai de z 0,6 a 5,9 (o patamar do 1o andar fica em z 5,0)."""
    passo = 0.3 if lod == 0 else 0.6
    deg = [(0.0, 0.9 + passo * i) for i in range(int(4.0 / passo) + 1) if 0.9 + passo * i <= 4.85]
    for x in (0.78, 1.12):
        m.bar((x, 0.8, 0.6), (x, 0.8, 5.9), 0.05, 0.016, P, skip_ends=False)
    for (_, z) in deg:
        m.bar((0.78, 0.8, z), (1.12, 0.8, z), 0.022, 0.022, P, skip_ends=True)
    if lod < 2:
        for x in (0.78, 1.12):
            m.bar((x, 0.8, 4.94), (x, 0.10, 4.94), 0.03, 0.03, P)
        m.bar((0.78, 0.8, 5.88), (1.12, 0.8, 5.88), 0.03, 0.03, P)


# ------------------------------------------------------------------ caixa d'agua (pivo no centro da base)
def build_CaixaDagua(m, lod):
    seg = {0: 20, 1: 14, 2: 10}[lod]
    F = "FERRUGEM"
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.1, sy * 1.1
            m.box((x - 0.25, y - 0.25, 0), (x + 0.25, y + 0.25, 0.15), "CONCRETO", skip=('-Z',))
            m.box((x - 0.08, y - 0.08, 0.15), (x + 0.08, y + 0.08, 2.45), F, skip=('-Z', '+Z'))
    lados = [((-1.1, -1.1), (1.1, -1.1)), ((1.1, -1.1), (1.1, 1.1)), ((1.1, 1.1), (-1.1, 1.1)), ((-1.1, 1.1), (-1.1, -1.1))]
    for (a, b) in lados:
        if lod == 0:
            m.bar((a[0], a[1], 0.4), (b[0], b[1], 2.2), 0.04, 0.04, F, skip_ends=True)
            m.bar((b[0], b[1], 0.4), (a[0], a[1], 2.2), 0.04, 0.04, F, skip_ends=True)
        elif lod == 1:
            m.bar((a[0], a[1], 1.3), (b[0], b[1], 1.3), 0.05, 0.05, F, skip_ends=True)
    for y in (-1.1, 1.1):
        m.box((-1.35, y - 0.09, 2.45), (1.35, y + 0.09, 2.65), F)
    zb = 2.65
    if lod < 2:
        for x in (-0.55, 0.0, 0.55):
            m.box((x - 0.07, -1.35, 2.65), (x + 0.07, 1.35, 2.75), F, skip=('-Z',))
        zb = 2.75
    zt = zb + 2.8
    m.lathe([(1.55, zb), (1.45, zt)], seg, "MADEIRA", chunk=2, cap_bot="PICHE")
    if lod < 2:
        for dz in (0.25, 0.95, 1.65, 2.35):
            r = 1.55 - 0.1 * dz / 2.8 + 0.02
            prof = [(r - 0.02, zb + dz), (r, zb + dz), (r, zb + dz + 0.06), (r - 0.02, zb + dz + 0.06)] if lod == 0 else [(r, zb + dz), (r, zb + dz + 0.06)]
            m.lathe(prof, seg, F)
    m.lathe([(1.40, zt), (1.63, zt - 0.06), (1.63, zt + 0.03), (0.0, zt + 0.85)], seg, "PICHE")
    m.lathe([(0.06, zt + 0.80), (0.06, zt + 0.98), (0.0, zt + 1.0)], 8 if lod < 2 else 6, GV)
    # escada de marinheiro (+X)
    if lod < 2:
        for y in (-0.2, 0.2):
            m.box((1.70, y - 0.02, 0.15), (1.74, y + 0.02, zt + 0.45), P, skip=('-Z',))
        passo = 0.3 if lod == 0 else 0.6
        z = 0.45
        while z < zt + 0.3:
            m.bar((1.72, -0.2, z), (1.72, 0.2, z), 0.022, 0.022, P, skip_ends=True)
            z += passo
        m.bar((1.72, -0.2, zt + 0.45), (1.50, -0.2, zt + 0.1), 0.03, 0.03, P)
        m.bar((1.72, 0.2, zt + 0.45), (1.50, 0.2, zt + 0.1), 0.03, 0.03, P)
        m.tube([(0.6, 0.3, zb), (0.6, 0.3, 0.45), (0.78, 0.3, 0.27), (1.9, 0.3, 0.27)], 0.07, 8 if lod == 0 else 6, GV, caps=True)


# ------------------------------------------------------------------ ar-condicionado de janela
# Pivo no centro de tras, embaixo (X = 0 e o fundo do aparelho). Encaixe sugerido na janela:
# mesmo transform do modulo + (X -0,12, Y +-1,0, Z 0,90): a parte de tras entra no vao.
def build_ArCondicionado(m, lod):
    m.box((0, -0.33, 0), (0.55, 0.33, 0.42), "AC_CAIXA", faces={'+X': "AC_FRENTE"},
          skip=() if lod < 2 else ('-X', '-Z'))
    if lod < 2:
        m.box((-0.02, -0.55, 0.0), (0.02, -0.33, 0.42), "AC_CAIXA", skip=('-X', '+Y'))
        m.box((-0.02, 0.33, 0.0), (0.02, 0.55, 0.42), "AC_CAIXA", skip=('-X', '-Y'))
        for y in (-0.25, 0.25):
            m.box((0.0, y - 0.02, -0.04), (0.50, y + 0.02, 0.0), GV, skip=('+Z', '-X'))
            m.bar((0.48, y, -0.03), (0.0, y, -0.38), 0.035, 0.035, GV)
    if lod == 0:
        m.box((0.53, -0.335, 0.40), (0.565, 0.335, 0.43), "AC_CAIXA", skip=('-X',))
        m.tube([(0.30, 0.25, 0.0), (0.30, 0.25, -0.14)], 0.012, 4, GV, caps=True)


# ------------------------------------------------------------------ antena (pivo no centro da base)
def build_Antena(m, lod):
    m.box((-0.3, -0.3, 0), (0.3, 0.3, 0.2), "CONCRETO", skip=('-Z',))
    sg = 8 if lod == 0 else 6
    m.lathe([(0.04, 0.2), (0.03, 5.6)], sg, GV, cap_top=GV)
    for z, L in ((4.3, 1.6), (5.1, 1.2)):
        m.bar((-L / 2, 0, z), (L / 2, 0, z), 0.025, 0.025, GV)
        if lod < 2:
            n = 7 if lod == 0 else 4
            for k in range(n):
                x = -L / 2 + 0.08 + (L - 0.16) * k / (n - 1)
                el = 1.0 - 0.45 * k / (n - 1)
                m.bar((x, -el / 2, z), (x, el / 2, z), 0.012, 0.012, GV, skip_ends=True)
    m.lathe([(0.05, 5.6), (0.05, 5.68), (0.0, 5.72)], 8, "LED")
    if lod < 2:
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            ax, ay = 2.0 * math.cos(a), 2.0 * math.sin(a)
            m.tube([(0, 0, 3.6), (ax, ay, 0.03)], 0.006, 4, GV)
            if lod == 0:
                m.box((ax - 0.08, ay - 0.08, 0), (ax + 0.08, ay + 0.08, 0.03), GV, skip=('-Z',))
    # parabolica virada para +X
    M = tr(0.14, 0, 1.7) @ roty(math.pi / 2)
    if lod < 2:
        prof = [(0.0, -0.02), (0.2, 0.01), (0.36, 0.06), (0.47, 0.11), (0.46, 0.13), (0.36, 0.08), (0.2, 0.03), (0.0, 0.0)]
        m.lathe(prof, 16 if lod == 0 else 10, "PRATO", M=M)
        m.bar((0.14, 0, 1.7), (0.0, 0, 1.7), 0.05, 0.05, GV)
        m.bar((0.15, 0, 1.24), (0.52, 0, 1.70), 0.015, 0.015, GV)
        m.box((0.50, -0.04, 1.66), (0.58, 0.04, 1.74), "PRATO")
    else:
        m.lathe([(0.0, -0.02), (0.46, 0.12), (0.0, 0.0)], 8, "PRATO", M=M)


# ------------------------------------------------------------------ outdoor de telhado (pivo no centro da base)
def build_Outdoor(m, lod):
    Z0, Z1, Y = 3.2, 6.4, 3.8
    Z = "ZARCAO"
    m.box((-0.12, -Y, Z0), (0.0, Y, Z1), "CHAPA", faces={'+X': "OUTDOOR"})
    if lod < 2:
        sk = ('-X',)
        m.box((0, -Y - 0.06, Z1), (0.07, Y + 0.06, Z1 + 0.08), P, skip=sk)
        m.box((0, -Y - 0.06, Z0 - 0.08), (0.07, Y + 0.06, Z0), P, skip=sk)
        m.box((0, -Y - 0.06, Z0), (0.07, -Y, Z1), P, skip=sk + ('+Z', '-Z'))
        m.box((0, Y, Z0), (0.07, Y + 0.06, Z1), P, skip=sk + ('+Z', '-Z'))
    for y in (-2.2, 2.2):
        m.box((-0.75, y - 0.1, 0.12), (-0.55, y + 0.1, Z1 - 0.2), Z, skip=('-Z',))
        m.box((-0.95, y - 0.25, 0), (-0.35, y + 0.25, 0.12), "CONCRETO", skip=('-Z',))
        if lod < 2:
            m.bar((-2.2, y, 0.06), (-0.65, y, 4.4), 0.12, 0.12, Z)
            m.box((-2.45, y - 0.2, 0), (-1.95, y + 0.2, 0.12), "CONCRETO", skip=('-Z',))
        for z in ((Z0 + 0.3, (Z0 + Z1) / 2, Z1 - 0.3) if lod < 2 else (Z0 + 0.3, Z1 - 0.3)):
            m.box((-0.55, y - 0.06, z - 0.06), (-0.12, y + 0.06, z + 0.06), Z, skip=('+X',))
    if lod < 2:
        for z in (Z0 + 0.3, Z1 - 0.3):
            m.box((-0.24, -Y + 0.2, z - 0.06), (-0.12, Y - 0.2, z + 0.06), Z, skip=('+X',))
    # passarela de manutencao
    zc = Z0 - 0.35
    m.box((0.0, -Y, zc - 0.05), (0.8, Y, zc), P, faces={'+Z': G, '-Z': G},
          parts={'+Z': (0.0, 0.0, 1.0, 0.66), '-Z': (0.0, 0.0, 1.0, 0.66)})
    for y in (-2.2, 2.2):
        m.bar((-0.55, y, zc - 0.9), (0.76, y, zc - 0.05), 0.06, 0.06, Z)
        m.box((-0.55, y - 0.05, zc - 0.1), (0.0, y + 0.05, zc - 0.05), Z, skip=('+X',))
    if lod < 2:
        for y in [(-Y + 2 * Y * k / 4) for k in range(5)]:
            m.box((0.76, y - 0.02, zc), (0.80, y + 0.02, zc + 0.9), P, skip=('-Z',))
        m.box((0.76, -Y, zc + 0.86), (0.80, Y, zc + 0.9), P)
        if lod == 0:
            m.box((0.765, -Y, zc + 0.45), (0.795, Y, zc + 0.48), P, skip=('-Y', '+Y'))
    # refletores apontados para o painel
    for y in (-2.85, -0.95, 0.95, 2.85):
        if lod < 2:
            m.bar((0.70, y, zc), (1.22, y, zc + 0.34), 0.04, 0.04, P)
        M = tr(1.28, y, zc + 0.42) @ roty(math.radians(35))
        m.xbox(M, (0.16, 0.30, 0.14), P, faces={'-X': "LAMPADA"}, skip=() if lod < 2 else ('+X', '-Z'))


# ------------------------------------------------------------------ claraboia (pivo no centro da base)
def build_Claraboia(m, lod):
    A, B = 0.75, 1.0
    m.box((-A - 0.1, -B - 0.1, 0), (A + 0.1, B + 0.1, 0.06), "PICHE", skip=('-Z',))
    m.box((-A, -B, 0.06), (A, B, 0.40), "CONCRETO", skip=('-Z', '+Z'))
    m.box((-A - 0.02, -B - 0.02, 0.40), (A + 0.02, B + 0.02, 0.44), GV, skip=('-Z',))
    ze, zr = 0.44, 0.95
    h = zr - ze
    m.rect((A, -B, ze), (0, 2 * B, 0), (-A, 0, h), "CLARAB")
    m.rect((-A, B, ze), (0, -2 * B, 0), (A, 0, h), "CLARAB")
    m.tri((A, B, ze), (-A, B, ze), (0, B, zr), "CLARAB")
    m.tri((-A, -B, ze), (A, -B, ze), (0, -B, zr), "CLARAB")
    if lod < 2:
        ys = (-B, -B / 3, B / 3, B) if lod == 0 else (-B, B)
        for y in ys:
            for sx in (1, -1):
                m.bar((sx * (A + 0.02), y, ze + 0.02), (0, y, zr + 0.02), 0.045, 0.035, GV)
        m.bar((0, -B - 0.03, zr + 0.03), (0, B + 0.03, zr + 0.03), 0.08, 0.05, GV)
        for sx in (1, -1):
            m.bar((sx * A, -B, ze + 0.02), (sx * A, B, ze + 0.02), 0.05, 0.04, GV)
