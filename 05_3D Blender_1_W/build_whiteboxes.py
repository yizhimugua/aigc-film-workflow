# -*- coding: utf-8 -*-
r"""
05_3D Blender_1_W — Blender 5.3.0 自动化 3D 场景白模与多机位渲染脚本
构建 3 套核心空间白模 (.blend) 并渲染 9 张空间一致性多机位参考图 (.png)
运行命令：
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python build_whiteboxes.py
"""
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

OUT_ROOT = Path(__file__).resolve().parent
BLEND_DIR = OUT_ROOT / "blend_files"
RENDER_DIR = OUT_ROOT / "renders"
BLEND_DIR.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 2
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    # 安全启用 AgX / Filmic 色彩管理
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    return scene


def make_mat(name, color, roughness=0.75, metallic=0.0, emission=None, emission_strength=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)
    return mat


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_box(name, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    assign_mat(obj, mat)
    return obj


def add_cyl(name, loc, radius, depth, mat, rot=(0, 0, 0), verts=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    assign_mat(obj, mat)
    return obj


def add_human_mannequin(name, loc, height, yaw_deg, mat_body, mat_head, seated=False):
    """创建带肩宽与朝向鼻尖指示的人体比例白模，便于严格核验 180° 轴线与过肩机位。"""
    parent = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(parent)
    parent.location = loc
    parent.rotation_euler = (0, 0, math.radians(yaw_deg))

    s = height / 1.72
    if seated:
        # 矮凳盘坐/坐姿（总高约 1.12*s）
        parts = [
            ("Pelvis", (0, 0, 0.34 * s), (0.40 * s, 0.34 * s, 0.16 * s), mat_body),
            ("Torso", (0, 0, 0.66 * s), (0.38 * s, 0.22 * s, 0.48 * s), mat_body),
            ("Shoulders", (0, 0, 0.86 * s), (0.46 * s, 0.20 * s, 0.12 * s), mat_body),
            ("Head", (0, 0, 1.04 * s), (0.17 * s, 0.20 * s, 0.23 * s), mat_head),
            ("NoseDir", (0, 0.13 * s, 1.04 * s), (0.04 * s, 0.09 * s, 0.04 * s), mat_head),
            ("Legs", (0, 0.22 * s, 0.20 * s), (0.46 * s, 0.34 * s, 0.18 * s), mat_body),
        ]
    else:
        parts = [
            ("LegL", (-0.10 * s, 0, 0.43 * s), (0.14 * s, 0.16 * s, 0.86 * s), mat_body),
            ("LegR", (0.10 * s, 0, 0.43 * s), (0.14 * s, 0.16 * s, 0.86 * s), mat_body),
            ("Torso", (0, 0, 1.14 * s), (0.38 * s, 0.22 * s, 0.56 * s), mat_body),
            ("Shoulders", (0, 0, 1.38 * s), (0.47 * s, 0.20 * s, 0.12 * s), mat_body),
            ("Head", (0, 0, 1.59 * s), (0.17 * s, 0.20 * s, 0.23 * s), mat_head),
            ("NoseDir", (0, 0.13 * s, 1.59 * s), (0.04 * s, 0.09 * s, 0.04 * s), mat_head),
        ]
    for pname, ploc, pscale, pmat in parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=ploc)
        p = bpy.context.active_object
        p.name = f"{name}_{pname}"
        p.scale = pscale
        assign_mat(p, pmat)
        p.parent = parent
    return parent


def point_camera_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera(name, loc, target, lens=35.0, ortho=False, ortho_scale=10.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(loc)
    point_camera_at(cam, target)
    return cam


def add_light(name, ltype, loc, energy, color=(1, 1, 1), size=1.0, rot=(0, 0, 0), radius=0.2):
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA":
        ldata.size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = Vector(loc)
    lobj.rotation_euler = rot
    return lobj


def render_cam(scene, cam, filename):
    scene.camera = cam
    out = str(RENDER_DIR / filename)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("Rendered:", out)


# ============================================================
# 1. 好花红村染坊院坝与晾布架（S01 / S11）
# ============================================================
def build_dye_workshop():
    scene = reset_scene()
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.48, 0.56, 0.68, 1.0)
    bg.inputs[1].default_value = 0.55

    m_stone = make_mat("ClayStone", (0.58, 0.57, 0.54), 0.9)
    m_wood = make_mat("ClayWood", (0.42, 0.34, 0.27), 0.8)
    m_roof = make_mat("ClayTile", (0.28, 0.30, 0.34), 0.85)
    m_indigo = make_mat("IndigoCloth", (0.16, 0.28, 0.50), 0.7)
    m_whitecloth = make_mat("WhiteCloth", (0.86, 0.85, 0.80), 0.75)
    m_vat = make_mat("DyeVat", (0.10, 0.18, 0.32), 0.3)
    m_shendong = make_mat("Char_ShenDong_Left", (0.76, 0.78, 0.80), 0.6)
    m_ayou = make_mat("Char_AYou_Right", (0.15, 0.30, 0.58), 0.6)
    m_head = make_mat("Char_Head", (0.88, 0.80, 0.72), 0.6)
    m_axis = make_mat("AxisLine", (0.95, 0.35, 0.20), 0.5, emission=(0.95, 0.35, 0.20), emission_strength=2.5)
    m_cat = make_mat("Cat_LanLan", (0.88, 0.56, 0.24), 0.7)

    # 院坝地面 & 围墙
    add_box("CourtyardFloor", (0, 0, -0.05), (16, 14, 0.1), m_stone)
    add_box("WallBack", (0, 6.2, 2.6), (16, 0.35, 5.2), m_wood)
    add_box("WallLeft", (-7.6, 0, 1.2), (0.35, 13, 2.4), m_stone)
    add_box("RoofOverhang", (0, 4.9, 4.8), (16.2, 3.6, 0.25), m_roof, rot=(math.radians(18), 0, 0))
    # 远山喀斯特锥峰轮廓
    for i, (px, py, rad, h) in enumerate([(-12, 24, 6, 13), (-2, 28, 8, 17), (10, 25, 7, 15)]):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=rad, radius2=0.8, depth=h, location=(px, py, h * 0.45))
        c = bpy.context.active_object
        c.name = f"KarstPeak_{i}"
        assign_mat(c, make_mat(f"Peak_{i}", (0.42, 0.48, 0.52), 0.95))

    # 染坊室内区：大染缸居左，长条案居右（严格呼应 SH_014）
    add_cyl("DyeVat_1", (-3.8, 4.2, 0.48), 0.65, 0.96, m_vat)
    add_cyl("DyeVat_2", (-2.2, 4.4, 0.48), 0.60, 0.96, m_vat)
    add_box("WorkTable", (2.6, 4.0, 0.42), (3.4, 1.1, 0.84), m_wood)
    add_box("TableClothWhite", (2.6, 4.0, 0.855), (2.2, 0.75, 0.02), m_whitecloth)
    add_cyl("CopperPot", (3.7, 4.1, 0.93), 0.14, 0.16, make_mat("Copper", (0.78, 0.48, 0.24), 0.35, 0.8))

    # 院坝成排晾布架 + 风浪弧度染布（严格呼应 SH_002 “开场即浪”）
    for row_idx, ry in enumerate([-1.8, 0.1, 2.0]):
        add_cyl(f"PoleL_{row_idx}", (-4.2, ry, 1.9), 0.07, 3.8, m_wood)
        add_cyl(f"PoleR_{row_idx}", (4.2, ry, 1.9), 0.07, 3.8, m_wood)
        add_cyl(f"Bar_{row_idx}", (0, ry, 3.4), 0.045, 8.8, m_wood, rot=(0, math.pi / 2, 0))
        for ci, cx in enumerate([-2.8, -0.9, 1.0, 2.8]):
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=14, size=1.0, location=(cx, ry, 2.05))
            cloth = bpy.context.active_object
            cloth.name = f"Cloth_{row_idx}_{ci}"
            cloth.scale = (1.15, 2.55, 1.0)
            cloth.rotation_euler = (math.pi / 2, 0, 0)
            bpy.ops.object.transform_apply(scale=True, rotation=True)
            # 施加被晨风向镜头方向 (-Y) 掀起的布浪曲线
            amp = 0.85 if row_idx == 0 else (0.55 if row_idx == 1 else 0.30)
            for v in cloth.data.vertices:
                t = max(0.0, (3.32 - (v.co.z + cloth.location.z)) / 2.55)
                v.co.y -= amp * (t ** 1.45) * (0.8 + 0.25 * math.sin(t * 5.0 + ci))
                v.co.z += 0.28 * amp * (t ** 1.8)
            assign_mat(cloth, m_indigo if (row_idx + ci) % 2 == 0 else m_whitecloth)

    # 条凳与橘猫“蓝蓝”
    add_box("Bench", (5.2, 0.8, 0.24), (1.8, 0.42, 0.48), m_wood)
    add_box("Cat_LanLan", (5.5, 0.8, 0.60), (0.38, 0.20, 0.24), m_cat)

    # 人物白模（双人 180° 轴线：沈东居左 x=-1.1，阿柚居右 x=+0.8）
    add_human_mannequin("ShenDong_Left", (-1.15, 2.8, 0), 1.78, 165, m_shendong, m_head)
    add_human_mannequin("AYou_Right", (0.75, 0.9, 0), 1.63, -20, m_ayou, m_head)

    # 180° 轴线可视化红条（仅贴地极细指示）
    add_box("Axis_180_Line", (-0.2, 2.8, 0.015), (6.5, 0.05, 0.02), m_axis)

    # 晨光低角度侧逆光（暖金）
    add_light("MorningSun", "SUN", (6, 12, 6), 4.2, color=(1.0, 0.82, 0.56),
              rot=(math.radians(68), math.radians(15), math.radians(-148)))
    add_light("SkyFill", "AREA", (0, -6, 6), 180, color=(0.72, 0.84, 1.0), size=8.0)

    cam_wave = add_camera("Cam_SH002_ClothWave", (0.2, -5.6, 1.48), (0.3, 1.5, 1.65), lens=28)
    cam_int = add_camera("Cam_SH014_Workshop", (-0.2, -0.5, 1.55), (0.1, 4.3, 1.25), lens=26)
    cam_top = add_camera("Cam_TOP_AxisPlan", (0, 1.2, 16.0), (0, 1.2, 0), ortho=True, ortho_scale=16.5)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "01_haohuohong_dye_workshop.blend"))
    render_cam(scene, cam_wave, "wb_S01_SH002_cloth_wave.png")
    render_cam(scene, cam_int, "wb_S01_SH014_workshop_interior.png")
    render_cam(scene, cam_top, "wb_S01_TOP_axis_plan.png")


# ============================================================
# 2. 肇兴侗寨深夜火塘夜谈间（S02 SH_053–062 严格空间锚点！）
# ============================================================
def build_firepit_room():
    scene = reset_scene()
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.02, 0.03, 0.06, 1.0)
    bg.inputs[1].default_value = 0.2

    m_wall = make_mat("DongWoodWall", (0.22, 0.16, 0.12), 0.88)
    m_floor = make_mat("DongFloor", (0.16, 0.13, 0.11), 0.92)
    m_stone = make_mat("PitStone", (0.28, 0.27, 0.26), 0.9)
    m_iron = make_mat("CastIron", (0.14, 0.14, 0.15), 0.45, 0.85)
    m_ember = make_mat("GlowingEmber", (1.0, 0.28, 0.06), 0.6, emission=(1.0, 0.25, 0.04), emission_strength=14.0)
    m_shendong = make_mat("Char_ShenDong_Left", (0.72, 0.73, 0.75), 0.65)
    m_ayou = make_mat("Char_AYou_Right", (0.14, 0.26, 0.48), 0.65)
    m_head = make_mat("Char_Head", (0.85, 0.72, 0.62), 0.6)
    m_axis = make_mat("Axis180_Indicator", (0.95, 0.30, 0.18), 0.5, emission=(0.95, 0.30, 0.18), emission_strength=3.0)
    m_cam_marker = make_mat("CamMarker", (0.20, 0.88, 0.55), 0.4, emission=(0.20, 0.88, 0.55), emission_strength=2.5)

    # 木屋房间（5.6m x 4.8m x 3.2m）
    add_box("Floor", (0, 0, -0.05), (6.0, 5.2, 0.1), m_floor)
    add_box("WallBack", (0, 2.2, 1.6), (6.0, 0.18, 3.2), m_wall)
    add_box("WallLeft", (-2.8, 0, 1.6), (0.18, 5.2, 3.2), m_wall)
    add_box("WallRight", (2.8, 0, 1.6), (0.18, 5.2, 3.2), m_wall)
    # 杉木板壁立柱纹理
    for bx in [-2.2, -1.4, -0.6, 0.2, 1.0, 1.8, 2.4]:
        add_box(f"Plank_{bx}", (bx, 2.09, 1.6), (0.08, 0.05, 3.2), make_mat(f"P{bx}", (0.17, 0.12, 0.09), 0.9))

    # 核心空间锚点 1：火塘位于两人正中偏左 (x = -0.18, y = 0.20)
    px, py = -0.18, 0.20
    add_box("FirepitRim_N", (px, py + 0.44, 0.08), (0.96, 0.12, 0.16), m_stone)
    add_box("FirepitRim_S", (px, py - 0.44, 0.08), (0.96, 0.12, 0.16), m_stone)
    add_box("FirepitRim_W", (px - 0.44, py, 0.08), (0.12, 0.80, 0.16), m_stone)
    add_box("FirepitRim_E", (px + 0.44, py, 0.08), (0.12, 0.80, 0.16), m_stone)
    # 炭堆
    for i, (ex, ey, ez, er) in enumerate([(0, 0, 0.08, 0.18), (-0.12, 0.08, 0.07, 0.11), (0.11, -0.06, 0.07, 0.12), (0.04, 0.11, 0.06, 0.09)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=er, location=(px + ex, py + ey, ez))
        emb = bpy.context.active_object
        emb.name = f"Ember_{i}"
        emb.scale = (1.2, 0.9, 0.55)
        assign_mat(emb, m_ember)

    # 核心空间锚点 2：铁链吊壶，壶嘴明确朝右倾斜 30°！
    add_cyl("KettleChain", (px, py, 1.85), 0.015, 2.3, m_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.16, location=(px, py, 0.58))
    kettle = bpy.context.active_object
    kettle.name = "HangingKettle"
    kettle.scale = (1.08, 1.08, 0.78)
    assign_mat(kettle, m_iron)
    # 壶嘴朝 +X（画面右侧）上仰 30°
    add_cyl("KettleSpout_Right30deg", (px + 0.21, py, 0.65), 0.024, 0.22, m_iron,
            rot=(0, math.radians(60), 0))
    add_cyl("KettleLid", (px, py, 0.71), 0.08, 0.04, m_iron)

    # 矮木凳
    add_box("Stool_ShenDong", (-1.12, 0.20, 0.14), (0.42, 0.30, 0.28), m_wall)
    add_box("Stool_AYou", (0.98, 0.20, 0.14), (0.42, 0.30, 0.28), m_wall)

    # 人物白模（严格 180° 轴线：沈东居左 x=-1.12 面向右，阿柚居右 x=+0.98 面向左）
    add_human_mannequin("ShenDong_Seated_Left", (-1.12, 0.20, 0.0), 1.78, -90, m_shendong, m_head, seated=True)
    add_human_mannequin("AYou_Seated_Right", (0.98, 0.20, 0.0), 1.63, 90, m_ayou, m_head, seated=True)

    # 核心空间锚点 3：暖红光源高度齐膝 (z=0.46m)，因火塘偏左 (-0.18)，自然令板壁影子右倾！
    add_light("Firepit_KeyLight_KneeHigh", "POINT", (px - 0.05, py - 0.08, 0.46), 72.0,
              color=(1.0, 0.36, 0.12), radius=0.14)
    add_light("Firepit_FillLow", "POINT", (px, py, 0.25), 25.0,
              color=(1.0, 0.24, 0.05), radius=0.22)
    # 窗纸极淡冷月光勾边
    add_light("MoonRim_Window", "AREA", (-2.4, 1.5, 1.8), 10.0, color=(0.42, 0.58, 0.92),
              size=1.2, rot=(math.radians(55), 0, math.radians(-115)))

    # 多机位（全部位于 180° 轴线 y < 0.20 的同一侧，绝不越轴！）
    cam_53 = add_camera("Cam_SH053_Master", (0.0, -2.55, 0.92), (-0.05, 0.25, 0.68), lens=32)
    cam_54 = add_camera("Cam_SH054_OTS_AYou", (-1.68, -0.78, 1.06), (0.85, 0.20, 0.92), lens=50)
    cam_55 = add_camera("Cam_SH055_OTS_ShenDong", (1.58, -0.78, 1.02), (-0.98, 0.20, 0.96), lens=50)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "02_zhaoxing_firepit_room.blend"))
    render_cam(scene, cam_53, "wb_S02_SH053_firepit_master.png")
    render_cam(scene, cam_54, "wb_S02_SH054_ots_ayou.png")
    render_cam(scene, cam_55, "wb_S02_SH055_ots_shendong.png")

    # 俯视 180° 轴线示意图（临时加亮并显示轴线和三机位标记块）
    add_box("AxisLine_180", (-0.07, 0.20, 0.02), (4.8, 0.06, 0.02), m_axis)
    for cname, cloc in [("M53", (0.0, -2.55, 0.5)), ("M54", (-1.68, -0.78, 0.5)), ("M55", (1.58, -0.78, 0.5))]:
        add_box(cname, cloc, (0.26, 0.26, 0.26), m_cam_marker)
    add_light("TopDiagLight", "SUN", (0, 0, 10), 2.5, color=(0.95, 0.95, 1.0))
    cam_top = add_camera("Cam_TOP_180Axis", (0, -0.85, 9.0), (0, -0.85, 0), ortho=True, ortho_scale=8.2)
    render_cam(scene, cam_top, "wb_S02_TOP_180axis_plan.png")


# ============================================================
# 3. 梵净山红云金顶与百步天梯（S05 SH_094 / SH_100）
# ============================================================
def build_fanjing_summit():
    scene = reset_scene()
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.76, 0.64, 0.50, 1.0)
    bg.inputs[1].default_value = 0.7

    m_rock = make_mat("FanjingRock", (0.34, 0.33, 0.35), 0.92)
    m_temple = make_mat("TempleRoof", (0.58, 0.34, 0.24), 0.7)
    m_cloud = make_mat("CloudSea", (0.94, 0.92, 0.88), 0.95)
    m_rail = make_mat("IronChain", (0.20, 0.20, 0.22), 0.5, 0.8)
    m_shendong = make_mat("Char_ShenDong_Left", (0.78, 0.79, 0.81), 0.6)
    m_ayou = make_mat("Char_AYou_Right", (0.16, 0.31, 0.56), 0.6)
    m_head = make_mat("Char_Head", (0.88, 0.79, 0.70), 0.6)

    # 前景观景石台 & 百步天梯台阶
    add_box("PlatformMain", (0, 0, -0.6), (6.5, 4.8, 1.2), m_rock)
    for st in range(12):
        add_box(f"Step_{st}", (-2.2, -2.5 - st * 0.45, -0.25 - st * 0.38), (1.4, 0.5, 0.42), m_rock)
    for rx in [-2.8, -1.2, 0.4, 2.0, 3.0]:
        add_cyl(f"Post_{rx}", (rx, 2.25, 0.52), 0.045, 1.05, m_rail)
    add_cyl("TopRail", (0.1, 2.25, 0.98), 0.025, 6.2, m_rail, rot=(0, math.pi / 2, 0))

    # 标志性红云金顶双峰孤柱 + 拱桥 + 双小殿
    add_box("GoldenPeak_Base", (-3.5, 22, -4), (9.5, 7.5, 18), m_rock)
    add_box("GoldenPeak_West", (-5.6, 22, 8.5), (3.6, 4.8, 9.0), m_rock)
    add_box("GoldenPeak_East", (-1.4, 22, 8.2), (3.5, 4.6, 8.4), m_rock)
    add_box("SkyBridge", (-3.5, 22, 9.6), (2.2, 1.5, 0.65), m_rock)
    add_box("Temple_W", (-5.6, 22, 13.8), (2.4, 2.6, 1.8), m_temple)
    add_box("Temple_E", (-1.4, 22, 13.2), (2.2, 2.5, 1.7), m_temple)

    # 远景蘑菇石剪影（基座扎实嵌入云海与山脊）
    add_box("Mushroom_BaseHill", (8.5, 18, -1.8), (5.2, 4.8, 4.6), m_rock)
    add_box("Mushroom_Stem", (8.5, 18, 2.0), (1.7, 1.7, 4.8), m_rock)
    add_box("Mushroom_Cap", (8.5, 18, 5.2), (3.6, 2.8, 2.2), m_rock, rot=(0, math.radians(-5), 0))

    # 万顷云海起伏片层
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=85, location=(0, 26, -2.5))
    cloud = bpy.context.active_object
    cloud.name = "CloudSeaMesh"
    for v in cloud.data.vertices:
        v.co.z += 1.8 * math.sin(v.co.x * 0.16) * math.cos(v.co.y * 0.14) + 0.9 * math.sin((v.co.x + v.co.y) * 0.25)
    assign_mat(cloud, m_cloud)

    # 两人并肩立于右下三分线望云海（沈东左、阿柚右，牵手间距紧贴）
    add_human_mannequin("ShenDong_Left", (1.22, 1.45, 0), 1.78, 0, m_shendong, m_head)
    add_human_mannequin("AYou_Right", (1.78, 1.45, 0), 1.63, 0, m_ayou, m_head)

    # 破云朝阳逆光（暖金）
    add_light("SunriseBreak", "SUN", (-15, 45, 14), 5.0, color=(1.0, 0.78, 0.45),
              rot=(math.radians(74), math.radians(-12), math.radians(160)))
    add_light("CloudBounce", "AREA", (0, 8, -1), 220, color=(0.95, 0.88, 0.78), size=14.0,
              rot=(math.radians(180), 0, 0))

    cam_94 = add_camera("Cam_SH094_SummitWide", (6.8, -8.8, 6.8), (-0.6, 15.0, 4.6), lens=21)
    cam_100 = add_camera("Cam_SH100_CloudSeaBack", (0.15, -3.4, 1.55), (-0.4, 16.0, 3.6), lens=35)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "03_fanjing_golden_summit.blend"))
    render_cam(scene, cam_94, "wb_S05_SH094_summit_wide.png")
    render_cam(scene, cam_100, "wb_S05_SH100_cloudsea_back.png")


if __name__ == "__main__":
    build_dye_workshop()
    build_firepit_room()
    build_fanjing_summit()
    print("ALL 3 BLENDER WHITEBOXES & 9 RENDERS COMPLETED!")
