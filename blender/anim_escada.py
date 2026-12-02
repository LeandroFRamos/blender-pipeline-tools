# Ryan: subida em escada de marinheiro (ciclo de 2 degraus = 24 quadros a 24 qps). Animação no lugar: o jogo sobe a cápsula.
# blender -b --factory-startup --python anim_escada.py -- <pasta_saida> [previa|teste] [exportar]
# Mãos e pés ficam presos nos degraus (descem junto com a escada, que no jogo é a cápsula subindo) e trocam de degrau
# num arco de Bézier. Pares diagonais: mão direita + pé esquerdo pousam no quadro 12; mão esquerda + pé direito no 24.
# Também é importado por anim_escada_topo.py (saída no topo): as funções recebem o Personagem.
# No jogo: tocar a 2x (1,2 m/s, decisão do usuário em 2026-11-03).
import sys
import math
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib
import bpy
from mathutils import Vector, Matrix, Quaternion
import lib_anim as L
importlib.reload(L)

BASE = os.path.join(HERE, "input", "SKM_UEFN_Mannequin.fbx")  # not included: export it from your own Unreal project
OUT = os.path.join(HERE, "output")

# ---------------- medidas (cm) ----------------
FPS = 24
CIC = 24                 # quadros por ciclo
PASSO = 30.0             # entre degraus (SM_Escada_Topo / SM_Escada_Base, LOD0)
V = 2 * PASSO / CIC      # a escada "desce" 2,5 cm por quadro em relação à raiz (= 60 cm/s a 1x)
ESC_F = 42.0             # plano dos degraus à frente da raiz
O = 1.5                  # altura do degrau 0 no quadro 1
VOO = 9                  # quadros no ar de cada membro (15 presos)
DZ = -16.0               # pelvis mais baixa que no idle (joelhos dobrados)

# membro: quadro em que pousa, lado (r), ajuste do osso em relação ao degrau (f, u); o degrau sai de ALVO_U
MEMBROS = {
    "mao_r": dict(pousa=12, r=12.0, df=-6.0, du=-5.0),
    "mao_l": dict(pousa=24, r=-12.0, df=-6.0, du=-5.0),
    "pe_l": dict(pousa=12, r=-11.0, df=-14.0, du=9.0),
    "pe_r": dict(pousa=24, r=11.0, df=-14.0, du=9.0),
}
ALVO_U = {"mao": 152.0, "pe": 43.0}   # altura aproximada (osso) ao pousar; o degrau é o mais próximo
OSSO = {"mao_r": "hand_r", "mao_l": "hand_l", "pe_r": "foot_r", "pe_l": "foot_l"}


def novo_ryan():
    """Manny em pose A. O FBX do esqueleto vem com um objeto-pai de escala 0,01: solta o pai (a armadura fica com escala
    0,01, como nos FBX de animação) para o movimento da raiz e a exportação funcionarem."""
    ry = L.Personagem(BASE, "Ryan", cor=(0.75, 0.12, 0.1, 1))
    pai = ry.arm.parent
    if pai is not None:
        mw = ry.arm.matrix_world.copy()
        ry.arm.parent = None
        ry.arm.matrix_world = mw
        bpy.data.objects.remove(pai)
        L.atualizar()
    return ry


def degrau_u(k, t):
    return O + PASSO * k - V * (t - 1)


for _nome, _m in MEMBROS.items():
    _m["tipo"] = "mao" if _nome.startswith("mao") else "pe"
    _m["k"] = round((ALVO_U[_m["tipo"]] - _m["du"] - O + V * (_m["pousa"] - 1)) / PASSO)


def bez(p0, c1, c2, p1, s):
    a = 1 - s
    return tuple(a ** 3 * x0 + 3 * a * a * s * x1 + 3 * a * s * s * x2 + s ** 3 * x3 for x0, x1, x2, x3 in zip(p0, c1, c2, p1))


def suave(s):
    s = min(max(s, 0.0), 1.0)
    return s * s * (3 - 2 * s)


def membro(nome, t):
    """Posição (f, r, u) do osso em relação à raiz e fase do voo (0..1, ou None se preso) no quadro t do ciclo."""
    m = MEMBROS[nome]
    s = (t - m["pousa"]) % CIC                       # quadros desde o último pouso
    pouso = (ESC_F + m["df"], m["r"], degrau_u(m["k"], m["pousa"]) + m["du"])
    if s < CIC - VOO:                                # preso: desce com o degrau
        return (pouso[0], pouso[1], pouso[2] - V * s), None
    s0 = CIC - VOO
    p0 = (pouso[0], pouso[1], pouso[2] - V * s0)     # solta do degrau 2 abaixo
    p1 = pouso                                       # mesma altura relativa um ciclo depois
    f = (s - s0) / VOO
    return arco(m["tipo"], p0, p1, suave(f)), f


def arco(tipo, p0, p1, e):
    """Troca de apoio: a mão sai para trás e para cima e chega por cima; o pé sai para trás e sobe."""
    if tipo == "mao":
        c1 = (p0[0] - 12, p0[1], p0[2] + 8)
        c2 = (p1[0] - 10, p1[1], p1[2] + 12)
    else:
        c1 = (p0[0] - 18, p0[1], p0[2] + 4)
        c2 = (p1[0] - 14, p1[1], p1[2] + 12)
    return bez(p0, c1, c2, p1, e)


def yaw_pe(ry):
    """Giro do pé para apontar para a frente."""
    if not hasattr(ry, "_yaw_pe"):
        pb = ry.arm.pose.bones
        ry._yaw_pe = {}
        for lado in ("r", "l"):
            d = L.sc(pb["ball_" + lado].head - pb["foot_" + lado].head)
            ry._yaw_pe[lado] = math.degrees(math.atan2(d[1], d[0]))
    return ry._yaw_pe


def corpo(p, t, ry):
    """Quadril, tronco, cabeça e dicas de cotovelo/joelho do ciclo (peso no pé que empurra, sobe a cada empurrão)."""
    ang = 2 * math.pi * (t - 12) / CIC
    lado = -math.sin(ang)                              # +1 = sobre a direita
    sobe = -math.cos(2 * ang)
    p["pelvis"] = (0.0 + 1.5 * sobe, 2.5 * lado, DZ + 2.0 * sobe)
    p["pelvis_rot"] = (6.0, -3.0 * lado, 4.0 * lado)
    p["tronco"] = (10.0, 2.0 * lado, -5.0 * lado)
    p["cabeca"] = (-14.0, 0.0, 3.0 * lado)
    p["cot_r"] = (-10.0, 30.0, -40.0)
    p["cot_l"] = (-10.0, -30.0, -40.0)
    p["joe_r"] = (60.0, 22.0, 0.0)
    p["joe_l"] = (60.0, -22.0, 0.0)


def pe_rot(ry, lado, voo, extra=(0.0, 0.0, 0.0)):
    ponta = 0.0 if voo is None else 22.0 * math.sin(math.pi * voo)   # ponta do pé desce no meio do voo
    return (ponta + extra[0], extra[1], yaw_pe(ry)[lado] + extra[2])


def pose_quadro(t, ry):
    p = dict(ry.defaults)
    alt = {}
    for nome in MEMBROS:
        p[nome], alt[nome] = membro(nome, t)
    corpo(p, t, ry)
    for lado in ("r", "l"):
        p["pe_" + lado + "_rot"] = pe_rot(ry, lado, alt["pe_" + lado])
    return p, alt


# ---------------- mãos ----------------
DEDOS = {"index": (40, 60, 40), "middle": (45, 65, 40), "ring": (45, 65, 40), "pinky": (45, 60, 40), "thumb": (10, 25, 25)}
PEGADA_DEGRAU = (0.75, 0.0, 0.65)     # direção dos dedos (f, r, u) ao agarrar o degrau por cima


def fechar_mao(ry, lado, g):
    """Fecha os dedos (g = 0 aberta, 1 agarrando)."""
    if g <= 0.001:
        return
    pb = ry.arm.pose.bones
    for dedo, angs in DEDOS.items():
        for i, a in enumerate(angs):
            n = f"{dedo}_0{i + 1}_{lado}"
            eixo = pb[n].matrix.col[2].to_3d().normalized()
            ry._girar(n, Matrix.Rotation(math.radians(a * g), 4, eixo))


def girar_mao(ry, lado, w, dedos=PEGADA_DEGRAU, polegar=None):
    """Vira a mão para agarrar por cima: dedos na direção 'dedos' (f, r, u), polegar para dentro (ou na direção 'polegar').
    w = 0 mantém a mão como o IK deixou; 1 = pegada completa."""
    if w <= 0.001:
        return
    pb = ry.arm.pose.bones
    piv = pb["hand_" + lado].head.copy()
    d0 = (pb["middle_01_" + lado].head - piv).normalized()
    t0 = (pb["index_01_" + lado].head - pb["pinky_01_" + lado].head).normalized()
    d1 = L.cs(dedos).normalized()
    t1 = L.cs(polegar).normalized() if polegar else (-L.R if lado == "r" else L.R)
    q = Quaternion().slerp(L._quat_frames(d0, t0, d1, t1), w)
    ry._girar("hand_" + lado, q.to_matrix().to_4x4(), piv)


def pegada(voo):
    """Quanto a mão está fechada e virada para o degrau conforme a fase do voo."""
    g = 1.0 if voo is None else max(0.0, 1.0 - 6.0 * min(voo, 1 - voo))   # abre logo que solta, fecha ao chegar
    return g, (1.0 if voo is None else max(0.35, g))


def aplicar(ry, t):
    p, alt = pose_quadro(t, ry)
    ry.pose(p)
    for lado in ("r", "l"):
        g, w = pegada(alt["mao_" + lado])
        girar_mao(ry, lado, w)
        fechar_mao(ry, lado, g)
    return p


def erro_alcance(ry, p, pior):
    pb = ry.arm.pose.bones
    for nome, osso in OSSO.items():
        err = (Vector(L.sc(pb[osso].head)) - Vector(p[nome])).length
        pior[nome] = max(pior.get(nome, 0), err)


# ---------------- prévia (Eevee) ----------------
def material(nome, cor, rug=0.6, met=0.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = cor
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Metallic"].default_value = met
    return m


def cena_eevee(ry, alvo_luz=(0, 0, 1.2)):
    sc = bpy.context.scene
    m_ryan = material("Ryan", (0.6, 0.1, 0.08, 1), 0.5)
    for o in ry.malha:
        o.data.materials.clear()
        o.data.materials.append(m_ryan)
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 5), rotation=(math.radians(50), 0, math.radians(-35)))
    bpy.context.active_object.data.energy = 3.5
    bpy.ops.object.light_add(type="AREA", location=(-1.5, 2.5, 2.5))
    luz = bpy.context.active_object
    luz.data.energy = 300
    luz.data.size = 3
    luz.rotation_euler = (Vector(alvo_luz) - luz.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("Mundo")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.08, 1)
    sc.world = w
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.eevee.taa_render_samples = 10
    sc.render.resolution_x, sc.render.resolution_y = 540, 960
    sc.render.image_settings.file_format = "PNG"


def cilindro(raio, p0, p1, mat, pai=None):
    """Barra entre dois pontos (m, coordenadas do Blender)."""
    a, b = Vector(p0), Vector(p1)
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=(b - a).length, location=(a + b) / 2, vertices=10)
    o = bpy.context.active_object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    o.data.materials.append(mat)
    if pai:
        o.parent = pai
    return o


def char_bl(f, r, u):
    """(f, r, u) em cm (personagem parado na origem, virado para -Y) -> metros no Blender."""
    return (-r / 100.0, -f / 100.0, u / 100.0)


def renderizar(cams, saida, quadros=None):
    sc = bpy.context.scene
    for nome, cam in cams.items():
        sc.camera = cam
        if quadros:
            for q in quadros:
                sc.frame_set(q)
                sc.render.filepath = f"{saida}/t_{nome}_{q:02d}.png"
                bpy.ops.render.render(write_still=True)
        else:
            sc.render.filepath = f"{saida}/{nome}_"
            bpy.ops.render.render(animation=True)


def principal():
    args = sys.argv[sys.argv.index("--") + 1:]
    saida = os.path.abspath(args[0])
    teste = "teste" in args          # só alguns quadros parados (rápido), inclusive close da mão
    previa = "previa" in args or teste
    L.nova_cena()
    sc = bpy.context.scene
    sc.render.fps = FPS
    ry = novo_ryan()
    pior = {}
    for t in range(1, CIC + 1):
        erro_alcance(ry, aplicar(ry, t), pior)
    print("erro máximo de alcance (cm):", {k: round(v, 1) for k, v in pior.items()})
    total = 3 * CIC if previa else CIC + 1
    for t in range(1, total + 1):
        aplicar(ry, ((t - 1) % CIC) + 1)
        ry.chavear(t)
    sc.frame_start, sc.frame_end = 1, total
    if "exportar" in args:
        ry.exportar(OUT + r"\RYAN_Escada.fbx")
    if not previa:
        return
    cena_eevee(ry)
    m_aco = material("Aco", (0.05, 0.05, 0.055, 1), 0.35, 0.8)
    m_par = material("Parede", (0.33, 0.2, 0.16, 1), 0.9)
    esc = bpy.data.objects.new("ESCADA", None)
    sc.collection.objects.link(esc)
    for r in (-20, 20):
        cilindro(0.022, char_bl(ESC_F, r, -300), char_bl(ESC_F, r, 900), m_aco, esc)
    for k in range(-8, 28):
        cilindro(0.016, char_bl(ESC_F, -20, O + PASSO * k), char_bl(ESC_F, 20, O + PASSO * k), m_aco, esc)
    for t in range(1, total + 1):                    # a escada desce (no jogo é a cápsula que sobe)
        esc.location = (0, 0, -V * ((t - 1) % CIC) / 100)
        esc.keyframe_insert("location", frame=t)
    for fc in esc.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    bpy.ops.mesh.primitive_plane_add(size=1, location=char_bl(ESC_F + 18, 0, 150), rotation=(math.pi / 2, 0, 0))
    par = bpy.context.active_object
    par.scale = (4, 6, 1)
    par.data.materials.append(m_par)
    cams = {
        "costas": L.camera("costas", (-0.9, 2.3, 1.7), (0, -0.25, 1.05), lente=28),
        "lado": L.camera("lado", (-2.6, -0.15, 1.15), (0, -0.2, 1.05), lente=30),
    }
    if teste:
        cams["mao"] = L.camera("mao", (-0.75, 0.15, 1.75), (-0.17, -0.38, 1.45), lente=50)
    renderizar(cams, saida, (1, 6, 12, 18) if teste else None)
    print("previa ok")


if __name__ == "__main__":
    principal()
    print("escada ok")
