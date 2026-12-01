"""Build and animate a rigged character natively in AniCraft from an input .fla file.

Creates:
- ./NhanVatDoiSong12_Rigged.anicraft
    * Clean isolated vector character with full 14-part armature rig (bone.add + bone.set_limits)
    * 5-frame native vector expression Graphic symbol (BieuCam) inside NV_Dau:
        0 = Binh tinh (Calm)
        1 = Cuoi noi (Happy Talking)
        2 = Nghiem tuc (Focused / Combat)
        3 = Hoang hot (Shocked / High Jump)
        4 = Nhay mat cuoi (Happy Blink / Smile)
    * Multi-action showcase animation:
        - Walk -> Run -> Jump -> Punch & High Kick Combo -> Happy Talk Finale
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CLI = BASE_DIR / "app" / "anicraft-cli.exe"
if len(sys.argv) > 1:
    FLA_SRC = Path(sys.argv[1])
elif (BASE_DIR / "Nhân Vật Đời Sống 12.fla").exists():
    FLA_SRC = BASE_DIR / "Nhân Vật Đời Sống 12.fla"
else:
    FLA_SRC = Path.home() / "Downloads" / "Nhân Vật Đời Sống 12.fla"
OUT_ANICRAFT = BASE_DIR / "NhanVatDoiSong12_Rigged.anicraft"
OUT_MP4 = BASE_DIR / "NhanVatDoiSong12_WalkTalk.mp4"
OUT_GIF = BASE_DIR / "NhanVatDoiSong12_WalkTalk.gif"
SCRATCH = Path(tempfile.gettempdir()) / "anicraft_rig_tmp"

# Exact order returned by edit.paste_in_place from Nhân Vật Đời Sống 12.fla (verified against element IDs)
PARTS = [
    ("L_Hand", 985),
    ("L_UpperArm", 990),
    ("L_Forearm", 995),
    ("L_Shoe", 1001),
    ("L_Shin", 1006),
    ("L_Thigh", 1011),
    ("R_Shoe", 1017),
    ("R_Shin", 1022),
    ("R_Thigh", 1027),
    ("R_Hand", 1031),
    ("Torso", 1065),
    ("R_UpperArm", 1070),
    ("R_Forearm", 1075),
    ("Head", 1080),
    ("Ear", 1084),
    ("Hair", 1200),
]
ORDERED_IDS = [pid for _, pid in PARTS]

# Desired back-to-front draw order on stage
DRAW_PARTS = [
    "L_Hand", "L_Forearm", "L_UpperArm",
    "L_Shoe", "L_Shin", "L_Thigh",
    "R_Shoe", "R_Shin", "R_Thigh",
    "Torso",
    "R_Hand", "R_Forearm", "R_UpperArm",
    "Head", "Ear", "Hair",
]

# Verified registration point of NV_Dau ([Head, Ear, Hair]) in stage coords
HEAD_REG_X = 520.6687
HEAD_REG_Y = 228.63629


def _run_cli(doc: Path, cmds: list[dict], save_to: Path | None = None, in_place: bool = False) -> list[dict]:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    script_file = SCRATCH / "rig_step.json"
    script_file.write_text(json.dumps(cmds, ensure_ascii=False), encoding="utf-8")
    args = [str(CLI), "run", str(doc), str(script_file)]
    if save_to is not None:
        if save_to.exists() and not in_place:
            save_to.unlink()
        if in_place:
            args.append("--in-place")
        args.extend(["--save", str(save_to)])
    res = subprocess.run(args, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"AniCraft CLI failed ({res.returncode}):\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}")
    return json.loads(res.stdout)


def _loc_path(d_stage: str) -> str:
    """Shift SVG path coordinates from stage space to NV_Dau symbol-local space."""
    tokens = d_stage.split()
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in ("M", "L", "Q", "C"):
            out.append(t)
            i += 1
        elif t == "Z":
            out.append("Z")
            i += 1
        else:
            sx = float(tokens[i]) - HEAD_REG_X
            sy = float(tokens[i + 1]) - HEAD_REG_Y
            out.append(f"{sx:.2f}")
            out.append(f"{sy:.2f}")
            i += 2
    return " ".join(out)


def _loc_ellipse(x: float, y: float, w: float, h: float, **kw) -> dict:
    return {
        "cmd": "draw.ellipse",
        "params": {
            "x": round(x - HEAD_REG_X, 2),
            "y": round(y - HEAD_REG_Y, 2),
            "w": w,
            "h": h,
            "object": True,
            **kw,
        },
    }


def _loc_shape(d_stage: str, **kw) -> dict:
    return {"cmd": "draw.path", "params": {"d": _loc_path(d_stage), "object": True, **kw}}


def _expr_art(expr_idx: int) -> list[dict]:
    """Return draw commands for expression k (0..4) in local NV_Dau coords."""
    c: list[dict] = []
    if expr_idx == 0:  # Binh tinh (Calm)
        c += [
            _loc_shape("M 476 225 Q 487 221 497 224", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_shape("M 517 224 Q 528 221 540 225", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_ellipse(478, 235, 17, 21, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(482, 239, 10, 13, fill="#191c24", stroke=None),
            _loc_ellipse(485, 241, 3.8, 3.8, fill="#ffffff", stroke=None),
            _loc_ellipse(519, 235, 18, 21, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(523, 239, 10, 13, fill="#191c24", stroke=None),
            _loc_ellipse(526, 241, 3.8, 3.8, fill="#ffffff", stroke=None),
            _loc_shape("M 500 256 L 496 265 L 502 267", stroke="#8a7f86", stroke_width=1.8, fill=None),
            _loc_shape("M 494 277 Q 507 284 519 276", stroke="#1f2430", stroke_width=2.4, fill=None),
        ]
    elif expr_idx == 1:  # Cuoi noi (Happy Talking)
        c += [
            _loc_shape("M 476 220 Q 487 214 497 219", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_shape("M 517 219 Q 528 214 540 220", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_ellipse(478, 235, 17, 20, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(482, 238, 10, 12, fill="#191c24", stroke=None),
            _loc_ellipse(485, 240, 4.0, 4.0, fill="#ffffff", stroke=None),
            _loc_ellipse(519, 235, 18, 20, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(523, 238, 10, 12, fill="#191c24", stroke=None),
            _loc_ellipse(526, 240, 4.0, 4.0, fill="#ffffff", stroke=None),
            _loc_shape("M 500 256 L 496 265 L 502 267", stroke="#8a7f86", stroke_width=1.8, fill=None),
            _loc_shape("M 491 273 Q 507 272 522 273 Q 519 291 506 291 Q 493 291 491 273 Z", fill="#8b1e24", stroke="#1f2430", stroke_width=2.0),
            _loc_shape("M 496 283 Q 506 279 516 283 Q 513 290 506 290 Q 499 290 496 283 Z", fill="#f06e78", stroke=None),
            _loc_ellipse(470, 261, 14, 7, fill="#ff8f9977", stroke=None),
            _loc_ellipse(532, 261, 14, 7, fill="#ff8f9977", stroke=None),
        ]
    elif expr_idx == 2:  # Nghiem tuc / Noi chuyen (Serious Speaking)
        c += [
            _loc_shape("M 476 222 L 498 229", stroke="#1f2430", stroke_width=3.0, fill=None),
            _loc_shape("M 516 229 L 540 222", stroke="#1f2430", stroke_width=3.0, fill=None),
            _loc_ellipse(478, 238, 17, 14, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(483, 240, 9, 10, fill="#191c24", stroke=None),
            _loc_ellipse(519, 238, 18, 14, fill="#ffffff", stroke="#1f2430", stroke_width=2.0),
            _loc_ellipse(524, 240, 9, 10, fill="#191c24", stroke=None),
            _loc_shape("M 500 256 L 496 265 L 502 267", stroke="#8a7f86", stroke_width=1.8, fill=None),
            _loc_shape("M 495 276 Q 507 274 519 277 Q 515 286 506 286 Q 498 286 495 276 Z", fill="#6e1b22", stroke="#1f2430", stroke_width=2.0),
        ]
    elif expr_idx == 3:  # Hoang hot (Shocked)
        c += [
            _loc_shape("M 476 216 Q 486 208 497 215", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_shape("M 517 215 Q 528 208 540 216", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_ellipse(476, 230, 21, 26, fill="#ffffff", stroke="#1f2430", stroke_width=2.2),
            _loc_ellipse(484, 240, 6, 7, fill="#191c24", stroke=None),
            _loc_ellipse(517, 230, 22, 26, fill="#ffffff", stroke="#1f2430", stroke_width=2.2),
            _loc_ellipse(525, 240, 6, 7, fill="#191c24", stroke=None),
            _loc_shape("M 500 258 L 496 266 L 502 268", stroke="#8a7f86", stroke_width=1.8, fill=None),
            _loc_ellipse(498, 273, 16, 18, fill="#7e1820", stroke="#1f2430", stroke_width=2.2),
        ]
    else:  # Nhay mat cuoi (Happy Blink ^ ^)
        c += [
            _loc_shape("M 476 223 Q 487 218 497 222", stroke="#1f2430", stroke_width=2.6, fill=None),
            _loc_shape("M 517 222 Q 528 218 540 223", stroke="#1f2430", stroke_width=2.6, fill=None),
            _loc_shape("M 478 247 Q 487 236 496 247", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_shape("M 518 247 Q 528 236 538 247", stroke="#1f2430", stroke_width=2.8, fill=None),
            _loc_shape("M 500 256 L 496 265 L 502 267", stroke="#8a7f86", stroke_width=1.8, fill=None),
            _loc_shape("M 493 276 Q 507 288 521 275", stroke="#1f2430", stroke_width=2.5, fill=None),
            _loc_ellipse(470, 261, 14, 7, fill="#ff8f9977", stroke=None),
            _loc_ellipse(532, 261, 14, 7, fill="#ff8f9977", stroke=None),
        ]
    return c


def build_rigged_character() -> None:
    if not CLI.exists():
        print(f"[LOI] Khong thay {CLI}. Hay chay CaiDat_va_Mo.bat de tai AniCraft truoc!")
        sys.exit(1)
    if not FLA_SRC.exists():
        print(f"[LOI] Khong tim thay file nguon .fla: {FLA_SRC}")
        print("Cach dung: python rig_nv12_demo.py <duong_dan_toi_file.fla>")
        sys.exit(1)

    print("1. Isolating character from FLA ->", OUT_ANICRAFT)
    r1 = _run_cli(
        FLA_SRC,
        [
            {"cmd": "scene.rename", "params": {"name": "Scene 1"}},
            {"cmd": "element.select", "params": {"ids": ORDERED_IDS}},
            {"cmd": "edit.copy", "params": {}},
            {"cmd": "layer.new", "params": {"name": "NV12_Art"}},
            {"cmd": "edit.paste_in_place", "params": {}},
            {"cmd": "layer.delete", "params": {"layer": 973}},
            {"cmd": "library.delete_unused", "params": {}},
        ],
        save_to=OUT_ANICRAFT,
    )
    pasted = r1[4]["pasted"]
    pmap = {name: new_id for (name, _), new_id in zip(PARTS, pasted)}

    print("2. Converting limbs, torso, and Head+Ear+Hair into Graphic Symbols...")
    s2: list[dict] = []
    for name in DRAW_PARTS:
        s2.append({"cmd": "element.select", "params": {"ids": [pmap[name]]}})
        s2.append({"cmd": "arrange.bring_to_front", "params": {}})

    sym_specs = [
        ("NV_BanTayTrai", [pmap["L_Hand"]]),
        ("NV_CangTayTrai", [pmap["L_Forearm"]]),
        ("NV_BapTayTrai", [pmap["L_UpperArm"]]),
        ("NV_GiayTrai", [pmap["L_Shoe"]]),
        ("NV_OngChanTrai", [pmap["L_Shin"]]),
        ("NV_DuiTrai", [pmap["L_Thigh"]]),
        ("NV_GiayPhai", [pmap["R_Shoe"]]),
        ("NV_OngChanPhai", [pmap["R_Shin"]]),
        ("NV_DuiPhai", [pmap["R_Thigh"]]),
        ("NV_Than", [pmap["Torso"]]),
        ("NV_BanTayPhai", [pmap["R_Hand"]]),
        ("NV_CangTayPhai", [pmap["R_Forearm"]]),
        ("NV_BapTayPhai", [pmap["R_UpperArm"]]),
        ("NV_Dau", [pmap["Head"], pmap["Ear"], pmap["Hair"]]),
    ]
    for sym_name, eids in sym_specs:
        s2.append({"cmd": "element.select", "params": {"ids": eids}})
        s2.append({"cmd": "modify.convert_to_symbol", "params": {"name": sym_name, "kind": "graphic"}})

    r2 = _run_cli(OUT_ANICRAFT, s2, save_to=OUT_ANICRAFT, in_place=True)
    inst_map = {sym_name: r2[len(PARTS) * 2 + idx * 2 + 1]["instance"] for idx, (sym_name, _) in enumerate(sym_specs)}

    print("3. Drawing 5 native vector facial expressions inside NV_Dau -> BieuCam...")
    head_inst = inst_map["NV_Dau"]
    s3: list[dict] = [
        {"cmd": "symbol.edit", "params": {"id": head_inst}},
        {"cmd": "timeline.insert_frame", "params": {"count": 4, "advance": False}},
        {"cmd": "layer.new", "params": {"name": "BieuCam"}},
    ]
    expr_labels = ["BinhTinh", "CuoiNoi", "NghiemTuc", "HoangHot", "NhayMat"]
    for k, lbl in enumerate(expr_labels):
        if k > 0:
            s3.append({"cmd": "timeline.insert_blank_keyframe", "params": {"frame": k, "advance": True}})
        else:
            s3.append({"cmd": "timeline.goto", "params": {"frame": 0}})
        s3.append({"cmd": "timeline.set_label", "params": {"frame": k, "label": lbl}})
        s3.extend(_expr_art(k))
    s3.extend([
        {"cmd": "symbol.exit", "params": {"all": True}},
        {"cmd": "element.select", "params": {"ids": [head_inst]}},
        {"cmd": "element.set_loop", "params": {"loop": "single_frame", "first_frame": 0}},
    ])
    _run_cli(OUT_ANICRAFT, s3, save_to=OUT_ANICRAFT, in_place=True)

    print("4. Attaching full hierarchical bone armature + joint rotation limits...")
    torso = inst_map["NV_Than"]
    r_bones_1 = _run_cli(
        OUT_ANICRAFT,
        [
            {"cmd": "bone.add", "params": {"from": torso, "to": head_inst, "head": [518, 294], "tail": [519, 228], "name": "Co_Dau"}},
            {"cmd": "bone.add", "params": {"from": torso, "to": inst_map["NV_DuiTrai"], "head": [495, 408], "tail": [499, 464], "name": "Dui_Trai"}},
            {"cmd": "bone.add", "params": {"from": torso, "to": inst_map["NV_DuiPhai"], "head": [529, 412], "tail": [533, 468], "name": "Dui_Phai"}},
            {"cmd": "bone.add", "params": {"from": torso, "to": inst_map["NV_BapTayTrai"], "head": [474, 322], "tail": [465, 369], "name": "BapTay_Trai"}},
            {"cmd": "bone.add", "params": {"from": torso, "to": inst_map["NV_BapTayPhai"], "head": [562, 320], "tail": [571, 368], "name": "BapTay_Phai"}},
        ],
        save_to=OUT_ANICRAFT,
        in_place=True,
    )
    b_head, b_lthigh, b_rthigh, b_luarm, b_ruarm = [x["bone"] for x in r_bones_1]
    arm_layer = r_bones_1[0]["layer"]

    r_bones_2 = _run_cli(
        OUT_ANICRAFT,
        [
            {"cmd": "bone.add", "params": {"parent": b_lthigh, "to": inst_map["NV_OngChanTrai"], "tail": [499, 535], "name": "OngChan_Trai"}},
            {"cmd": "bone.add", "params": {"parent": b_rthigh, "to": inst_map["NV_OngChanPhai"], "tail": [533, 539], "name": "OngChan_Phai"}},
            {"cmd": "bone.add", "params": {"parent": b_luarm, "to": inst_map["NV_CangTayTrai"], "tail": [463, 411], "name": "CangTay_Trai"}},
            {"cmd": "bone.add", "params": {"parent": b_ruarm, "to": inst_map["NV_CangTayPhai"], "tail": [574, 410], "name": "CangTay_Phai"}},
        ],
        save_to=OUT_ANICRAFT,
        in_place=True,
    )
    b_lshin, b_rshin, b_lfarm, b_rfarm = [x["bone"] for x in r_bones_2]

    r_bones_3 = _run_cli(
        OUT_ANICRAFT,
        [
            {"cmd": "bone.add", "params": {"parent": b_lshin, "to": inst_map["NV_GiayTrai"], "tail": [468, 550], "name": "Giay_Trai"}},
            {"cmd": "bone.add", "params": {"parent": b_rshin, "to": inst_map["NV_GiayPhai"], "tail": [502, 554], "name": "Giay_Phai"}},
            {"cmd": "bone.add", "params": {"parent": b_lfarm, "to": inst_map["NV_BanTayTrai"], "tail": [462, 434], "name": "BanTay_Trai"}},
            {"cmd": "bone.add", "params": {"parent": b_rfarm, "to": inst_map["NV_BanTayPhai"], "tail": [576, 432], "name": "BanTay_Phai"}},
        ],
        save_to=OUT_ANICRAFT,
        in_place=True,
    )
    b_lshoe, b_rshoe, b_lhand, b_rhand = [x["bone"] for x in r_bones_3]

    # Set clean anatomical rotation limits on every joint + rename armature layer
    _run_cli(
        OUT_ANICRAFT,
        [
            {"cmd": "layer.rename", "params": {"layer": arm_layer, "name": "BoXuong_NV12"}},
            {"cmd": "bone.set_limits", "params": {"bone": b_head, "constrain": True, "min": -22, "max": 22}},
            {"cmd": "bone.set_limits", "params": {"bone": b_lthigh, "constrain": True, "min": -50, "max": 50}},
            {"cmd": "bone.set_limits", "params": {"bone": b_rthigh, "constrain": True, "min": -50, "max": 50}},
            {"cmd": "bone.set_limits", "params": {"bone": b_lshin, "constrain": True, "min": -70, "max": 12}},
            {"cmd": "bone.set_limits", "params": {"bone": b_rshin, "constrain": True, "min": -70, "max": 12}},
            {"cmd": "bone.set_limits", "params": {"bone": b_lshoe, "constrain": True, "min": -30, "max": 35}},
            {"cmd": "bone.set_limits", "params": {"bone": b_rshoe, "constrain": True, "min": -30, "max": 35}},
            {"cmd": "bone.set_limits", "params": {"bone": b_luarm, "constrain": True, "min": -80, "max": 60}},
            {"cmd": "bone.set_limits", "params": {"bone": b_ruarm, "constrain": True, "min": -60, "max": 80}},
            {"cmd": "bone.set_limits", "params": {"bone": b_lfarm, "constrain": True, "min": -115, "max": 35}},
            {"cmd": "bone.set_limits", "params": {"bone": b_rfarm, "constrain": True, "min": -45, "max": 115}},
            {"cmd": "bone.set_limits", "params": {"bone": b_lhand, "constrain": True, "min": -40, "max": 40}},
            {"cmd": "bone.set_limits", "params": {"bone": b_rhand, "constrain": True, "min": -40, "max": 40}},
        ],
        save_to=OUT_ANICRAFT,
        in_place=True,
    )

    # Restore exact verified stacking order inside BoXuong_NV12 BEFORE extending frames
    doc_json = json.loads(OUT_ANICRAFT.read_text(encoding="utf-8"))
    tl_layers = doc_json["document"]["scenes"][0]["timeline"]["layers"]
    arm_obj = next(l for l in tl_layers if l["id"] == arm_layer)
    els_by_id = {e["id"]: e for e in arm_obj["keyframes"][0]["elements"]}
    clean_order = [
        inst_map["NV_GiayTrai"],
        inst_map["NV_OngChanTrai"],
        inst_map["NV_DuiTrai"],
        inst_map["NV_GiayPhai"],
        inst_map["NV_OngChanPhai"],
        inst_map["NV_DuiPhai"],
        inst_map["NV_BanTayTrai"],
        inst_map["NV_CangTayTrai"],
        inst_map["NV_BapTayTrai"],
        inst_map["NV_Than"],
        inst_map["NV_BanTayPhai"],
        inst_map["NV_CangTayPhai"],
        inst_map["NV_BapTayPhai"],
        inst_map["NV_Dau"],
    ]
    arm_obj["keyframes"][0]["elements"] = [els_by_id[eid] for eid in clean_order]
    OUT_ANICRAFT.write_text(json.dumps(doc_json), encoding="utf-8")

    print("5. Animating 120-frame Walk -> Run -> Jump -> Fight -> Talk showcase...")
    # Extend timeline cleanly to 120 frames; start on right (+340px) so character moves cleanly across stage
    anim_cmds: list[dict] = [
        {"cmd": "timeline.insert_frame", "params": {"all_layers": True, "count": 119, "advance": False}},
        {"cmd": "timeline.goto", "params": {"frame": 0}},
        {"cmd": "bone.pose", "params": {"layer": arm_layer, "frame": 0, "dx": 340.0, "dy": 0.0}},
    ]

    expr_per_kf: dict[int, int] = {}

    # Pose helper (armature angles + post-pass SingleFrame facial expression switch)
    def add_pose(frame: int, angles: dict[int, float], dx: float = 0.0, dy: float = 0.0, expr: int | None = None, easing: str = "SineInOut") -> None:
        if dx != 0.0 or dy != 0.0:
            anim_cmds.append({"cmd": "bone.pose", "params": {"layer": arm_layer, "frame": frame, "dx": dx, "dy": dy}})
        for b_id, ang in angles.items():
            anim_cmds.append({"cmd": "bone.pose", "params": {"layer": arm_layer, "frame": frame, "bone": b_id, "angle": ang}})
        if expr is not None:
            expr_per_kf[frame] = expr
        anim_cmds.append({"cmd": "timeline.set_easing", "params": {"layer": arm_layer, "frame": frame, "easing": easing}})

    # --- 1. WALK (0..28) ---
    add_pose(0, {
        b_head: -2, b_lthigh: 24, b_lshin: -12, b_lshoe: 10, b_rthigh: -20, b_rshin: -26, b_rshoe: -8,
        b_luarm: -20, b_lfarm: 12, b_lhand: 0, b_ruarm: 22, b_rfarm: 20, b_rhand: 5,
    }, expr=0)
    add_pose(7, {
        b_head: 2, b_lthigh: 2, b_lshin: -6, b_lshoe: 2, b_rthigh: 12, b_rshin: -40, b_rshoe: 12,
        b_luarm: 0, b_lfarm: 10, b_lhand: 0, b_ruarm: 0, b_rfarm: 14, b_rhand: 0,
    }, dx=-45, dy=-6, expr=0)
    add_pose(14, {
        b_head: -2, b_lthigh: -22, b_lshin: -28, b_lshoe: -10, b_rthigh: 26, b_rshin: -12, b_rshoe: 10,
        b_luarm: 22, b_lfarm: 22, b_lhand: 5, b_ruarm: -20, b_rfarm: 12, b_rhand: 0,
    }, dx=-45, dy=6, expr=4)
    add_pose(21, {
        b_head: 2, b_lthigh: 14, b_lshin: -40, b_lshoe: 12, b_rthigh: 2, b_rshin: -6, b_rshoe: 2,
        b_luarm: 2, b_lfarm: 12, b_lhand: 0, b_ruarm: 2, b_rfarm: 14, b_rhand: 0,
    }, dx=-45, dy=-6, expr=0)

    # --- 2. RUN (28..48) ---
    add_pose(28, {
        b_head: -4, b_lthigh: 34, b_lshin: -14, b_lshoe: 12, b_rthigh: -30, b_rshin: -42, b_rshoe: -12,
        b_luarm: -34, b_lfarm: 28, b_lhand: 5, b_ruarm: 38, b_rfarm: 56, b_rhand: 10,
    }, dx=-55, dy=6, expr=2)
    add_pose(33, {
        b_head: 2, b_lthigh: 4, b_lshin: -8, b_lshoe: 2, b_rthigh: 18, b_rshin: -56, b_rshoe: 14,
        b_luarm: 0, b_lfarm: 20, b_lhand: 0, b_ruarm: 0, b_rfarm: 40, b_rhand: 0,
    }, dx=-60, dy=-11, expr=2)
    add_pose(38, {
        b_head: -4, b_lthigh: -30, b_lshin: -42, b_lshoe: -12, b_rthigh: 34, b_rshin: -14, b_rshoe: 12,
        b_luarm: 38, b_lfarm: 34, b_lhand: 10, b_ruarm: -34, b_rfarm: 44, b_rhand: 5,
    }, dx=-60, dy=11, expr=2)
    add_pose(43, {
        b_head: 2, b_lthigh: 18, b_lshin: -56, b_lshoe: 14, b_rthigh: 4, b_rshin: -8, b_rshoe: 2,
        b_luarm: 2, b_lfarm: 22, b_lhand: 0, b_ruarm: 2, b_rfarm: 38, b_rhand: 0,
    }, dx=-60, dy=-11, expr=2)

    # --- 3. JUMP (48..70, dy sum returns cleanly to 0) ---
    add_pose(48, {
        b_head: -8, b_lthigh: 28, b_lshin: -52, b_lshoe: 16, b_rthigh: 22, b_rshin: -46, b_rshoe: 14,
        b_luarm: -18, b_lfarm: 24, b_lhand: 0, b_ruarm: -14, b_rfarm: 26, b_rhand: 0,
    }, dx=-30, dy=26, expr=2, easing="CubicInOut")
    add_pose(53, {
        b_head: 10, b_lthigh: 46, b_lshin: -68, b_lshoe: 14, b_rthigh: 28, b_rshin: -62, b_rshoe: 10,
        b_luarm: 56, b_lfarm: 20, b_lhand: 10, b_ruarm: 48, b_rfarm: 32, b_rhand: 10,
    }, dx=-35, dy=-120, expr=3, easing="CubicOut")
    add_pose(58, {
        b_head: 4, b_lthigh: 38, b_lshin: -64, b_lshoe: 8, b_rthigh: 32, b_rshin: -58, b_rshoe: 6,
        b_luarm: 40, b_lfarm: 26, b_lhand: 5, b_ruarm: 34, b_rfarm: 30, b_rhand: 5,
    }, dx=-25, dy=-22, expr=3)
    add_pose(64, {
        b_head: -6, b_lthigh: 24, b_lshin: -46, b_lshoe: 14, b_rthigh: 14, b_rshin: -40, b_rshoe: 12,
        b_luarm: -10, b_lfarm: 22, b_lhand: 0, b_ruarm: -8, b_rfarm: 24, b_rhand: 0,
    }, dx=-20, dy=134, expr=2, easing="CubicIn")
    add_pose(70, {
        b_head: -5, b_lthigh: 20, b_lshin: -24, b_lshoe: 8, b_rthigh: -18, b_rshin: -22, b_rshoe: -6,
        b_luarm: 36, b_lfarm: 32, b_lhand: 12, b_ruarm: 20, b_rfarm: 74, b_rhand: 15,
    }, dy=-7, expr=2, easing="CubicOut")

    # --- 4. FIGHT: LEAD PUNCH -> CROSS PUNCH -> HIGH KICK -> GUARD (75..98) ---
    add_pose(75, {
        b_head: -8, b_lthigh: 26, b_lshin: -20, b_lshoe: 6, b_rthigh: -24, b_rshin: -14, b_rshoe: -8,
        b_luarm: 58, b_lfarm: 10, b_lhand: 22, b_ruarm: -10, b_rfarm: 72, b_rhand: 10,
    }, dx=-26, dy=-4, expr=2, easing="CubicOut")
    add_pose(81, {
        b_head: -4, b_lthigh: 14, b_lshin: -16, b_lshoe: 4, b_rthigh: -14, b_rshin: -22, b_rshoe: -6,
        b_luarm: -12, b_lfarm: 24, b_lhand: 0, b_ruarm: 68, b_rfarm: 14, b_rhand: 22,
    }, dx=-22, dy=2, expr=2, easing="CubicOut")
    add_pose(88, {
        b_head: 8, b_lthigh: 50, b_lshin: 8, b_lshoe: 14, b_rthigh: -14, b_rshin: -12, b_rshoe: 0,
        b_luarm: 38, b_lfarm: 28, b_lhand: 10, b_ruarm: -8, b_rfarm: 82, b_rhand: 12,
    }, dx=-18, dy=-16, expr=2, easing="CubicOut")
    add_pose(96, {
        b_head: 0, b_lthigh: 2, b_lshin: -2, b_lshoe: 0, b_rthigh: -2, b_rshin: -2, b_rshoe: 0,
        b_luarm: 8, b_lfarm: 18, b_lhand: -4, b_ruarm: 16, b_rfarm: 68, b_rhand: 15,
    }, dy=18, expr=1, easing="CubicOut")

    # --- 5. HAPPY TALK & SMILE FINALE (104..119) ---
    add_pose(104, {
        b_head: -6, b_lthigh: 2, b_lshin: -2, b_lshoe: 0, b_rthigh: -2, b_rshin: -2, b_rshoe: 0,
        b_luarm: 42, b_lfarm: 35, b_lhand: 15, b_ruarm: 10, b_rfarm: 46, b_rhand: 10,
    }, dy=-2, expr=1)
    add_pose(112, {
        b_head: -4, b_lthigh: 2, b_lshin: -2, b_lshoe: 0, b_rthigh: -2, b_rshin: -2, b_rshoe: 0,
        b_luarm: 16, b_lfarm: 28, b_lhand: 5, b_ruarm: 12, b_rfarm: 56, b_rhand: 12,
    }, dy=2, expr=4)
    add_pose(119, {
        b_head: 0, b_lthigh: 0, b_lshin: 0, b_lshoe: 0, b_rthigh: 0, b_rshin: 0, b_rshoe: 0,
        b_luarm: 2, b_lfarm: 12, b_lhand: 0, b_ruarm: 12, b_rfarm: 42, b_rhand: 8,
    }, expr=1)

    _run_cli(OUT_ANICRAFT, anim_cmds, save_to=OUT_ANICRAFT, in_place=True)

    # Apply SingleFrame expression switches cleanly to NV_Dau on each BoXuong_NV12 keyframe
    doc_final = json.loads(OUT_ANICRAFT.read_text(encoding="utf-8"))
    doc_final["document"].setdefault("library_tree", {})["folders"] = []
    tl_layers = doc_final["document"]["scenes"][0]["timeline"]["layers"]
    arm_obj = next(l for l in tl_layers if l["id"] == arm_layer)
    for kf in arm_obj["keyframes"]:
        kstart = kf["start"]
        if kstart in expr_per_kf:
            for el in kf["elements"]:
                if el["id"] == head_inst and "Symbol" in el["kind"]:
                    el["kind"]["Symbol"]["loop_mode"] = "SingleFrame"
                    el["kind"]["Symbol"]["first_frame"] = expr_per_kf[kstart]
    OUT_ANICRAFT.write_text(json.dumps(doc_final), encoding="utf-8")
    print("6. Saved final rigged AniCraft file:", OUT_ANICRAFT)


if __name__ == "__main__":
    build_rigged_character()
