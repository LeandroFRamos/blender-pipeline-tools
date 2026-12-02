# Biblioteca de animação por script para o Manny (UEFN) no Blender 4.4 — Código Prisma.
# Convenções (verificadas no teste de ida e volta UE <-> Blender):
#   - A armadura importada se chama "root" e é o osso raiz no UE; mover o OBJETO = root motion (1 m no Blender = 100 cm no UE).
#   - Espaço da armadura em cm. Frente do personagem = -Y, direita = -X, cima = +Z.
#   - Parâmetros de pose em "espaço do personagem": (frente, direita, cima) em cm; ângulos em graus:
#       pitch > 0 = inclina para a frente; roll > 0 = inclina para a direita; yaw > 0 = gira para a esquerda.
# Poses-chave: {quadro: {param: valor}}; params ausentes usam o valor base (idle).
#   raiz (f,r,u) | pelvis (f,r,u) | pelvis_rot (p,r,y) | tronco (p,r,y) | cabeca (p,r,y)
#   mao_r / mao_l / pe_r / pe_l (f,r,u) relativos à raiz | cot_r / cot_l / joe_r / joe_l: dica de cotovelo/joelho (f,r,u) relativa ao ombro/quadril
#   pe_r_rot / pe_l_rot (p,r,y) | mao_r_rot / mao_l_rot (p,r,y)
import math
import bpy
from mathutils import Matrix, Vector, Quaternion

F = Vector((0, -1, 0))
R = Vector((-1, 0, 0))
U = Vector((0, 0, 1))
FPS = 30
TRONCO = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
PESCOCO = ["neck_01", "neck_02", "head"]


def cs(v):
    """(f,r,u) -> vetor no espaço da armadura."""
    return F * v[0] + R * v[1] + U * v[2]


def sc(v):
    """vetor da armadura -> (f,r,u)."""
    return (v.dot(F), v.dot(R), v.dot(U))


def rot_char(p, r, y):
    """Rotação (pitch frente, roll direita, yaw esquerda) em graus no espaço da armadura."""
    mp = Matrix.Rotation(math.radians(-p), 4, R)
    mr = Matrix.Rotation(math.radians(r), 4, F)
    my = Matrix.Rotation(math.radians(y), 4, U)
    return my @ mp @ mr


def nova_cena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc_ = bpy.context.scene
    sc_.render.fps = FPS
    return sc_


def atualizar():
    bpy.context.view_layer.update()


class Personagem:
    def __init__(self, fbx_idle, nome, loc_m=(0, 0, 0), yaw=0.0, cor=(0.6, 0.6, 0.6, 1)):
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fbx_idle, automatic_bone_orientation=False, ignore_leaf_bones=False)
        novos = [o for o in bpy.data.objects if o not in antes]
        self.arm = next(o for o in novos if o.type == "ARMATURE")
        self.malha = [o for o in novos if o.type == "MESH"]
        self.nome = nome
        self.arm.name = "ARM_" + nome
        for m in self.malha:
            m.name = "MALHA_" + nome
            m.color = cor
        sc_ = bpy.context.scene
        sc_.frame_set(1)
        atualizar()
        pb = self.arm.pose.bones
        for b in pb:
            b.rotation_mode = "QUATERNION"
        self.base = {b.name: b.matrix_basis.copy() for b in pb}
        # descarta a animação do idle: a base fica gravada nas matrizes
        self.arm.animation_data_clear()
        for b in pb:
            b.matrix_basis = self.base[b.name]
        self.loc0 = Vector(loc_m)
        self.yaw0 = yaw
        self.arm.location = self.loc0
        self.arm.rotation_mode = "XYZ"
        self.arm.rotation_euler = (0, 0, math.radians(yaw))
        atualizar()
        self.j = {n: pb[n].head.copy() for n in ("pelvis", "upperarm_r", "upperarm_l", "lowerarm_r", "lowerarm_l", "hand_r", "hand_l",
                                                  "thigh_r", "thigh_l", "calf_r", "calf_l", "foot_r", "foot_l", "head")}
        self.base_mat = {b.name: b.matrix.copy() for b in pb}
        self.defaults = {
            "raiz": (0, 0, 0), "raiz_yaw": 0.0, "pelvis": (0, 0, 0), "pelvis_rot": (0, 0, 0), "tronco": (0, 0, 0), "cabeca": (0, 0, 0),
            "mao_r": sc(self.j["hand_r"]), "mao_l": sc(self.j["hand_l"]), "pe_r": sc(self.j["foot_r"]), "pe_l": sc(self.j["foot_l"]),
            "cot_r": (-30, 45, -30), "cot_l": (-30, -45, -30), "joe_r": (60, 10, -40), "joe_l": (60, -10, -40),
            "pe_r_rot": (0, 0, 0), "pe_l_rot": (0, 0, 0), "mao_r_rot": (0, 0, 0), "mao_l_rot": (0, 0, 0),
        }

    # ---------------- aplicação de pose ----------------
    def _set(self, nome, mat):
        self.arm.pose.bones[nome].matrix = mat
        atualizar()

    def _girar(self, nome, rot4, pivo=None):
        pb = self.arm.pose.bones[nome]
        m = pb.matrix.copy()
        p = m.to_translation() if pivo is None else pivo
        nova = Matrix.Translation(p) @ rot4 @ Matrix.Translation(-p) @ m
        self._set(nome, nova)

    def _ik(self, sup, inf, ext, alvo, dica):
        pb = self.arm.pose.bones
        S = pb[sup].head.copy()
        E0 = pb[inf].head.copy()
        W0 = pb[ext].head.copy()
        a, b = (E0 - S).length, (W0 - E0).length
        T = alvo.copy()
        d = (T - S).length
        d = max(min(d, a + b - 0.05), abs(a - b) + 0.5)
        u = (T - S).normalized()
        T = S + u * d
        x = (a * a - b * b + d * d) / (2 * d)
        h = math.sqrt(max(a * a - x * x, 0.0))
        P = S + dica
        v = (P - S) - u * (P - S).dot(u)
        if v.length < 1e-4:
            v = (E0 - S) - u * (E0 - S).dot(u)
        v.normalize()
        E = S + u * x + v * h
        # superior: alinha (dir, normal da dobra)
        n0 = (E0 - S).cross(W0 - E0)
        if n0.length < 1e-5:
            n0 = (E0 - S).cross(dica)
        n1 = (E - S).cross(T - E)
        q1 = _quat_frames((E0 - S).normalized(), n0.normalized(), (E - S).normalized(), n1.normalized())
        self._girar(sup, q1.to_matrix().to_4x4(), S)
        # inferior: leva o punho/tornozelo ao alvo
        E1 = pb[inf].head.copy()
        W1 = pb[ext].head.copy()
        q2 = (W1 - E1).normalized().rotation_difference((T - E1).normalized())
        self._girar(inf, q2.to_matrix().to_4x4(), E1)

    def pose(self, p):
        pb = self.arm.pose.bones
        for b in pb:
            b.matrix_basis = self.base[b.name]
        atualizar()
        raiz = cs(p["raiz"])
        self.arm.location = self.loc0 + _mundo(self.yaw0, raiz) / 100.0
        self.arm.rotation_euler = (0, 0, math.radians(self.yaw0 + p["raiz_yaw"]))
        atualizar()
        # pelvis
        pm = pb["pelvis"].matrix.copy()
        piv = pm.to_translation()
        self._set("pelvis", Matrix.Translation(piv + cs(p["pelvis"])) @ rot_char(*p["pelvis_rot"]) @ Matrix.Translation(-piv) @ pm)
        # tronco e cabeça (distribuídos)
        for n in TRONCO:
            self._girar(n, rot_char(*[v / len(TRONCO) for v in p["tronco"]]))
        for n in PESCOCO:
            self._girar(n, rot_char(*[v / len(PESCOCO) for v in p["cabeca"]]))
        # pés (IK + mantém a orientação do pé no mundo)
        for lado in ("r", "l"):
            rot_pe = self.base_mat["foot_" + lado].to_quaternion()
            self._ik("thigh_" + lado, "calf_" + lado, "foot_" + lado, cs(p["pe_" + lado]), cs(p["joe_" + lado]))
            pos = pb["foot_" + lado].head.copy()
            q = rot_char(*p["pe_" + lado + "_rot"]).to_quaternion() @ rot_pe
            self._set("foot_" + lado, Matrix.Translation(pos) @ q.to_matrix().to_4x4())
        # mãos (IK; a mão mantém a rotação relativa ao antebraço + ajuste)
        for lado in ("r", "l"):
            self._ik("upperarm_" + lado, "lowerarm_" + lado, "hand_" + lado, cs(p["mao_" + lado]), cs(p["cot_" + lado]))
            if any(p["mao_" + lado + "_rot"]):
                self._girar("hand_" + lado, rot_char(*p["mao_" + lado + "_rot"]))
        # ossos de IK do UE seguem pés e mãos (o IK de pernas do GASP usa esses ossos)
        for ik, osso in (("ik_foot_r", "foot_r"), ("ik_foot_l", "foot_l"), ("ik_hand_gun", "hand_r"), ("ik_hand_r", "hand_r"), ("ik_hand_l", "hand_l")):
            if ik in pb:
                self._set(ik, pb[osso].matrix.copy())

    def chavear(self, quadro):
        for b in self.arm.pose.bones:
            b.keyframe_insert("rotation_quaternion", frame=quadro)
            b.keyframe_insert("location", frame=quadro)
        self.arm.keyframe_insert("location", frame=quadro)
        self.arm.keyframe_insert("rotation_euler", frame=quadro)

    def animar(self, chaves, total, parcial=False):
        """chaves: {quadro: params}. Interpola e recalcula o IK em todo quadro de 1..total.
        parcial=False: cada chave é uma pose completa (o que falta volta ao valor base).
        parcial=True: cada parâmetro interpola só entre as chaves em que aparece (o quadro 1 é a base, se não for dado).
        raiz/raiz_yaw interpolam de forma linear; o resto, suave."""
        qs = sorted(chaves)
        if parcial:
            trilhas = {}
            for k in self.defaults:
                pts = [(q, chaves[q][k]) for q in qs if k in chaves[q]]
                if not pts or pts[0][0] > 1:
                    pts.insert(0, (1, self.defaults[k]))
                trilhas[k] = pts
        else:
            cheias = {q: {**self.defaults, **chaves[q]} for q in qs}
            trilhas = {k: [(q, cheias[q][k]) for q in qs] for k in self.defaults}
        for fr in range(1, total + 1):
            p = {}
            for k, pts in trilhas.items():
                a = max([x for x in pts if x[0] <= fr], default=pts[0], key=lambda x: x[0])
                b = min([x for x in pts if x[0] >= fr], default=pts[-1], key=lambda x: x[0])
                t = 0.0 if a[0] == b[0] else (fr - a[0]) / (b[0] - a[0])
                if not k.startswith("raiz"):
                    t = t * t * (3 - 2 * t)
                va, vb = a[1], b[1]
                if isinstance(va, (int, float)):
                    p[k] = va + (vb - va) * t
                else:
                    p[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
            self.pose(p)
            self.chavear(fr)
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, total

    def junta_mundo(self, nome, quadro=None):
        if quadro is not None:
            bpy.context.scene.frame_set(quadro)
        return self.arm.matrix_world @ self.arm.pose.bones[nome].head

    def mundo_para_char(self, pmundo, raiz=(0, 0, 0)):
        """Ponto do mundo -> (f,r,u) relativo à raiz deste personagem na pose base."""
        m = Matrix.Translation(self.loc0) @ Matrix.Rotation(math.radians(self.yaw0), 4, "Z") @ Matrix.Scale(0.01, 4)
        local = m.inverted() @ pmundo
        return sc(local - cs(raiz))

    def exportar(self, caminho):
        outros = [o for o in bpy.data.objects if o.type == "ARMATURE" and o is not self.arm]
        nomes = {o: o.name for o in outros}
        for o in outros:
            o.name = "x_" + o.name
        nome_antigo = self.arm.name
        self.arm.name = "root"
        # a exportação usa a raiz no lugar e na direção de origem: tira o deslocamento e o giro da cena de prévia
        acao = self.arm.animation_data.action
        loc = {fc.array_index: fc for fc in acao.fcurves if fc.data_path == "location"}
        rotz = [fc for fc in acao.fcurves if fc.data_path == "rotation_euler" and fc.array_index == 2]
        backup = {}
        for fc in list(loc.values()) + rotz:
            backup[(fc.data_path, fc.array_index)] = [(kp.co.y, kp.handle_left.y, kp.handle_right.y) for kp in fc.keyframe_points]
        c, s_ = math.cos(math.radians(-self.yaw0)), math.sin(math.radians(-self.yaw0))
        n = len(loc[0].keyframe_points)
        for k in range(n):
            for attr in ("co", "handle_left", "handle_right"):
                x = getattr(loc[0].keyframe_points[k], attr).y - self.loc0[0]
                y = getattr(loc[1].keyframe_points[k], attr).y - self.loc0[1]
                getattr(loc[0].keyframe_points[k], attr).y = x * c - y * s_
                getattr(loc[1].keyframe_points[k], attr).y = x * s_ + y * c
                getattr(loc[2].keyframe_points[k], attr).y -= self.loc0[2]
        for fc in rotz:
            for kp in fc.keyframe_points:
                for attr in ("co", "handle_left", "handle_right"):
                    getattr(kp, attr).y -= math.radians(self.yaw0)
        bpy.ops.object.select_all(action="DESELECT")
        self.arm.select_set(True)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.export_scene.fbx(filepath=caminho, use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False,
                                 bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                                 bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", global_scale=1.0,
                                 primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="NULL")
        # desfaz
        for fc in list(loc.values()) + rotz:
            for kp, (v, hl, hr) in zip(fc.keyframe_points, backup[(fc.data_path, fc.array_index)]):
                kp.co.y, kp.handle_left.y, kp.handle_right.y = v, hl, hr
        self.arm.name = nome_antigo
        for o, n in nomes.items():
            o.name = n
        print("exportado", caminho)


def _mundo(yaw, v):
    return Matrix.Rotation(math.radians(yaw), 4, "Z") @ v


def _quat_frames(d0, n0, d1, n1):
    """Rotação que leva o par (d0, n0) ao par (d1, n1)."""
    b0 = Matrix((d0, n0, d0.cross(n0).normalized())).transposed()
    n0o = (n0 - d0 * n0.dot(d0)).normalized()
    n1o = (n1 - d1 * n1.dot(d1)).normalized()
    b0 = Matrix((d0, n0o, d0.cross(n0o))).transposed()
    b1 = Matrix((d1, n1o, d1.cross(n1o))).transposed()
    return (b1 @ b0.transposed()).to_quaternion()


# ---------------- prévia ----------------
def camera(nome, pos, alvo, lente=35):
    cam = bpy.data.objects.get(nome) or bpy.data.objects.new(nome, bpy.data.cameras.new(nome))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(alvo) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lente
    return cam


def renderizar(pasta, prefixo, quadros, cams, res=360):
    sc_ = bpy.context.scene
    sc_.render.engine = "BLENDER_WORKBENCH"
    sc_.display.shading.color_type = "OBJECT"
    sc_.display.shading.show_shadows = True
    sc_.render.resolution_x = sc_.render.resolution_y = res
    if not any(o.type == "MESH" and o.name.startswith("CHAO") for o in bpy.data.objects):
        bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
        bpy.context.active_object.name = "CHAO"
        bpy.context.active_object.color = (0.25, 0.25, 0.28, 1)
    saidas = []
    for cam in cams:
        sc_.camera = bpy.data.objects[cam]
        for q in quadros:
            sc_.frame_set(q)
            sc_.render.filepath = f"{pasta}/{prefixo}_{cam}_{q:03d}.png"
            bpy.ops.render.render(write_still=True)
            saidas.append(sc_.render.filepath)
    return saidas
