# Geometria com UV explicito no atlas (trim sheet) - roda dentro do Blender 4.4.
# Unidade: metro. Z para cima, frente +X. Cada face recebe UV de uma regiao do atlas:
#   - regiao "tile" (tijolo, concreto, granito): UV em metros, face cortada nas bordas do ladrilho
#     (os modulos vizinhos casam o desenho porque a fase do ladrilho comeca em Y = -2, Z = 0);
#   - demais regioes: a face ocupa a regiao inteira ("fit") ou uma fracao dela ("part").
import bpy, bmesh, math
from mathutils import Vector, Matrix

INSET = 3  # px de margem nas regioes "fit" (evita puxar cor da vizinha)


class Malha:
    def __init__(self, atlas, res=2048, origem=(0.0, -2.0, 0.0)):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UV0")
        self.atlas = atlas; self.res = res
        self.org = Vector(origem)
        self.M = Matrix.Identity(4)

    # ---------------------------------------------------------- UV
    def reg_uv(self, reg, inset=True):
        x0, y0, x1, y1, tile = self.atlas[reg]
        k = INSET if (inset and tile is None) else 0
        R = self.res
        return ((x0 + k) / R, 1 - (y1 - k) / R, (x1 - k) / R, 1 - (y0 + k) / R)

    def _face(self, pts, uvs, mat=0):
        vs = [self.bm.verts.new(self.M @ Vector(p)) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = mat
        for l, uv in zip(f.loops, uvs):
            l[self.uv].uv = uv
        return f

    def rect(self, o, du, dv, reg, mat=0, part=None, flipu=False):
        """Retangulo plano o -> o+du -> o+du+dv -> o+dv (normal = du x dv)."""
        o = Vector(o); du = Vector(du); dv = Vector(dv)
        tile = self.atlas[reg][4]
        u0, v0, u1, v1 = self.reg_uv(reg)
        if tile is None or part is not None:
            if part is not None:
                a, b, c, d = part
                u0, u1 = u0 + (u1 - u0) * a, u0 + (u1 - u0) * c
                v0, v1 = v0 + (v1 - v0) * b, v0 + (v1 - v0) * d
            if flipu:
                u0, u1 = u1, u0
            self._face([o, o + du, o + du + dv, o + dv], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat)
            return
        tw, th = tile
        Lu, Lv = du.length, dv.length
        eu, ev = du.normalized(), dv.normalized()
        s0 = (o - self.org).dot(eu); t0 = (o - self.org).dot(ev)
        def cuts(a, L, T):
            xs = [a]; k = math.floor(a / T + 1e-6) + 1
            while k * T < a + L - 1e-6:
                xs.append(k * T); k += 1
            xs.append(a + L)
            return xs
        ss = cuts(s0, Lu, tw); ts = cuts(t0, Lv, th)
        for i in range(len(ss) - 1):
            for j in range(len(ts) - 1):
                sa, sb, ta, tb = ss[i], ss[i + 1], ts[j], ts[j + 1]
                ki = math.floor((sa + sb) / 2 / tw); kj = math.floor((ta + tb) / 2 / th)
                fa, fb = (sa - ki * tw) / tw, (sb - ki * tw) / tw
                ga, gb = (ta - kj * th) / th, (tb - kj * th) / th
                P = o + eu * (sa - s0) + ev * (ta - t0)
                A, B = eu * (sb - sa), ev * (tb - ta)
                uv = lambda f, g: (u0 + (u1 - u0) * f, v0 + (v1 - v0) * g)
                self._face([P, P + A, P + A + B, P + B], [uv(fa, ga), uv(fb, ga), uv(fb, gb), uv(fa, gb)], mat)

    # ---------------------------------------------------------- primitivas
    def box(self, mn, mx, reg, faces=None, skip=(), mat=0, parts=None):
        """Caixa alinhada. reg = regiao padrao; faces = {'+X': regiao, ...} sobrescreve;
        skip = faces omitidas; parts = {'+X': (a,b,c,d)} fracao da regiao."""
        mn = Vector(mn); mx = Vector(mx)
        Lx, Ly, Lz = mx - mn
        F = {
            '+X': ((mx.x, mn.y, mn.z), (0, Ly, 0), (0, 0, Lz)),
            '-X': ((mn.x, mx.y, mn.z), (0, -Ly, 0), (0, 0, Lz)),
            '+Y': ((mx.x, mx.y, mn.z), (-Lx, 0, 0), (0, 0, Lz)),
            '-Y': ((mn.x, mn.y, mn.z), (Lx, 0, 0), (0, 0, Lz)),
            '+Z': ((mx.x, mn.y, mx.z), (0, Ly, 0), (-Lx, 0, 0)),
            '-Z': ((mn.x, mn.y, mn.z), (0, Ly, 0), (Lx, 0, 0)),
        }
        faces = faces or {}; parts = parts or {}
        for k, (o, du, dv) in F.items():
            if k in skip:
                continue
            r = faces.get(k, reg)
            if r is None:
                continue
            m_ = mat[k] if isinstance(mat, dict) else mat
            self.rect(o, du, dv, r, m_, part=parts.get(k))

    def xbox(self, M, size, reg, faces=None, skip=(), parts=None):
        """Caixa centrada na origem local com tamanho size, transformada por M (fit/part)."""
        old = self.M; self.M = old @ M
        sx, sy, sz = size
        self.box((-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2), reg, faces, skip, parts=parts)
        self.M = old

    def bar(self, a, b, w, h, reg, up=(0, 0, 1), skip_ends=False, faces=None):
        """Barra de secao w x h entre os pontos a e b."""
        a = Vector(a); b = Vector(b); d = b - a; L = d.length
        x = d.normalized(); upv = Vector(up)
        if abs(x.dot(upv)) > 0.99:
            upv = Vector((1, 0, 0)) if abs(x.x) < 0.9 else Vector((0, 1, 0))
        y = upv.cross(x).normalized(); z = x.cross(y)
        R = Matrix((x, y, z)).transposed().to_4x4()
        M = Matrix.Translation((a + b) / 2) @ R
        self.xbox(M, (L, w, h), reg, faces=faces, skip=('+X', '-X') if skip_ends else ())

    def tube(self, pts, r, seg, reg, caps=False, mat=0):
        pts = [Vector(p) for p in pts]
        rings = []; u = None; tprev = None
        for k, p in enumerate(pts):
            if k == 0: t = (pts[1] - pts[0]).normalized()
            elif k == len(pts) - 1: t = (pts[-1] - pts[-2]).normalized()
            else: t = ((pts[k] - pts[k - 1]).normalized() + (pts[k + 1] - pts[k]).normalized()).normalized()
            if u is None:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u = tprev.rotation_difference(t) @ u; u = (u - t * u.dot(t)).normalized()
            tprev = t; v = t.cross(u).normalized()
            rings.append([p + (u * math.cos(2 * math.pi * (i + 0.5) / seg) + v * math.sin(2 * math.pi * (i + 0.5) / seg)) * r for i in range(seg)])
        u0, v0, u1, v1 = self.reg_uv(reg)
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for i in range(seg):
                j = (i + 1) % seg
                fa, fb = i / seg, (i + 1) / seg
                self._face([A[i], A[j], B[j], B[i]],
                           [(u0 + (u1 - u0) * fa, v0), (u0 + (u1 - u0) * fb, v0), (u0 + (u1 - u0) * fb, v1), (u0 + (u1 - u0) * fa, v1)], mat)
        if caps:
            for ring, rev in ((rings[0], True), (rings[-1], False)):
                rr = list(reversed(ring)) if rev else ring
                self._face(rr, [(u0 + (u1 - u0) * (0.5 + 0.5 * math.cos(2 * math.pi * i / seg)),
                                 v0 + (v1 - v0) * (0.5 + 0.5 * math.sin(2 * math.pi * i / seg))) for i in range(seg)], mat)

    def lathe(self, prof, seg, reg, M=None, chunk=None, cap_top=None, cap_bot=None, mat=0, vfit=True):
        """Superficie de revolucao em torno de Z. prof = [(raio, z)]. chunk = k: cada segmento usa 1/k da
        largura da regiao (em vez de a volta inteira ocupar a regiao)."""
        old = self.M
        if M is not None:
            self.M = old @ M
        u0, v0, u1, v1 = self.reg_uv(reg)
        rings = [[Vector((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] for (r, z) in prof]
        acc = [0.0]
        for k in range(1, len(prof)):
            acc.append(acc[-1] + math.hypot(prof[k][0] - prof[k - 1][0], prof[k][1] - prof[k - 1][1]))
        tot = acc[-1] or 1.0
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            ga, gb = acc[k] / tot, acc[k + 1] / tot
            for i in range(seg):
                j = (i + 1) % seg
                if chunk:
                    c = i % chunk; fa, fb = c / chunk, (c + 1) / chunk
                else:
                    fa, fb = i / seg, (i + 1) / seg
                q = [A[i], A[j], B[j], B[i]]; uvq = [(fa, ga), (fb, ga), (fb, gb), (fa, gb)]
                if prof[k][0] < 1e-6:
                    q = [A[i], B[j], B[i]]; uvq = [(fa, ga), (fb, gb), (fa, gb)]
                elif prof[k + 1][0] < 1e-6:
                    q = [A[i], A[j], B[i]]; uvq = [(fa, ga), (fb, ga), (fa, gb)]
                self._face(q, [(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b) for a, b in uvq], mat)
        for ring, r_, rev, rg in ((rings[0], prof[0][0], True, cap_bot), (rings[-1], prof[-1][0], False, cap_top)):
            if rg is None or r_ < 1e-6:
                continue
            cu0, cv0, cu1, cv1 = self.reg_uv(rg)
            rr = list(reversed(ring)) if rev else ring
            idx = list(reversed(range(seg))) if rev else list(range(seg))
            self._face(rr, [(cu0 + (cu1 - cu0) * (0.5 + 0.5 * math.cos(2 * math.pi * i / seg)),
                             cv0 + (cv1 - cv0) * (0.5 + 0.5 * math.sin(2 * math.pi * i / seg))) for i in idx], mat)
        self.M = old

    def tri(self, a, b, c, reg, mat=0):
        u0, v0, u1, v1 = self.reg_uv(reg)
        self._face([a, b, c], [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)], mat)

    # ---------------------------------------------------------- parede com furos
    def parede(self, x, y0, y1, z0, z1, reg, furos=(), normal=1, mat=0):
        """Face plana em X = x (normal +X se normal=1) com furos retangulares [(ya, yb, za, zb)]."""
        ys = sorted({y0, y1, *[f[0] for f in furos], *[f[1] for f in furos]})
        zs = sorted({z0, z1, *[f[2] for f in furos], *[f[3] for f in furos]})
        ys = [y for y in ys if y0 <= y <= y1]; zs = [z for z in zs if z0 <= z <= z1]
        for i in range(len(ys) - 1):
            for j in range(len(zs) - 1):
                ya, yb, za, zb = ys[i], ys[i + 1], zs[j], zs[j + 1]
                cy, cz = (ya + yb) / 2, (za + zb) / 2
                if any(f[0] < cy < f[1] and f[2] < cz < f[3] for f in furos):
                    continue
                if normal > 0:
                    self.rect((x, ya, za), (0, yb - ya, 0), (0, 0, zb - za), reg, mat)
                else:
                    self.rect((x, yb, za), (0, ya - yb, 0), (0, 0, zb - za), reg, mat)

    def vao(self, ya, yb, za, zb, prof, reg, sem=()):
        """Faces internas (requadro) de um furo na parede X = 0, indo ate X = -prof."""
        d = prof
        if 'esq' not in sem: self.box((-d, ya - 0.01, za), (0, ya, zb), reg, skip=('+X', '-X', '-Y', '+Z', '-Z'))
        if 'dir' not in sem: self.box((-d, yb, za), (0, yb + 0.01, zb), reg, skip=('+X', '-X', '+Y', '+Z', '-Z'))
        if 'cima' not in sem: self.box((-d, ya, zb), (0, yb, zb + 0.01), reg, skip=('+X', '-X', '+Y', '-Y', '+Z'))
        if 'baixo' not in sem: self.box((-d, ya, za - 0.01), (0, yb, za), reg, skip=('+X', '-X', '+Y', '-Y', '-Z'))

    # ---------------------------------------------------------- fim
    def objeto(self, nome, col, mats):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
        for m in mats:
            me.materials.append(m)
        try:
            me.shade_smooth()
        except Exception:
            for p in me.polygons: p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=math.radians(32))
        except Exception as e:
            print("sharp", e)
        o = bpy.data.objects.new(nome, me); col.objects.link(o)
        return o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def rotx(a): return Matrix.Rotation(a, 4, 'X')
def roty(a): return Matrix.Rotation(a, 4, 'Y')
def rotz(a): return Matrix.Rotation(a, 4, 'Z')
def tr(x, y, z): return Matrix.Translation((x, y, z))
