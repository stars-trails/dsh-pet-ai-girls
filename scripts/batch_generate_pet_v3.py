"""Batch generate all 19 persona-driven GPT Dragon Girl (v3 refined proportions) animations.

Outputs cleanly into D:\\ElseProj\\WAN\\v3\\ (keeping v1 and v2 untouched).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wan_clip as gen  # noqa: E402
import process_greenscreen as post  # noqa: E402

WAN_ROOT = Path(r"D:\ElseProj\WAN")
V2_ROOT = WAN_ROOT / "v3"
FRONT_IMG = "gpt-dragon-v3-front-832x480.png"
SLEEP_IMG = "gpt-dragon-v3-sleep-832x480.png"

PREFIX = (
    "固定机位，纯粹均匀的纯绿色绿幕背景（#00FF00），无阴影无渐变无地面线。"
    "画面正中央的白发紫眼修长Q版白龙大小姐保持清晰稳定的二次元赛璐璐线稿画风，头身比与大小全程固定，"
    "所有动作与道具全程保持在绿幕中央安全区内，绝不触碰或超出画面边缘，无镜头推拉晃动。"
    "任何道具与特效都从无到有自然凝聚出现，并在动作结束前彻底消散，末帧画面干净无残留。"
)

CLIPS = [
    {
        "name": "idle",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6201,
        "prompt": (
            PREFIX + "白龙大小姐保持原地优雅正面站立，双脚不动。她平稳轻柔地呼吸，胸口与白色长裙微微起伏，"
            "温柔从容地眨眼两次；中段优雅地抬起右手轻拢一下耳畔一缕银白卷发再轻轻放下，"
            "头顶呆毛、背后白紫小龙翼与身后的白紫鳞尾悠闲舒缓地微幅摆动，神态高贵安然，首尾无缝回到标准正面站立。"
        ),
    },
    {
        "name": "turn",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6202,
        "prompt": (
            PREFIX + "白龙大小姐双脚原地轴心轻盈半转身：先优雅地向左轻旋展示侧脸、飘逸银白长卷发、舒展的白紫龙翼与修长白紫鳞尾，"
            "白色长裙裙摆随旋转轻轻扬起，她微微挑眉回头瞥了一眼带着几分大小姐从容气质，随后轻快旋回正面，微笑眨眼恢复标准正面站立。"
        ),
    },
    {
        "name": "glide",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6203,
        "prompt": (
            PREFIX + "白龙大小姐优雅地展开背后白紫龙翼，双脚轻盈离地悬浮半空，身体微微前倾呈高贵滑翔姿态，"
            "白紫龙翼有节奏地大幅优雅扇动，银白长发、白紫礼裙飘带与长龙尾向后自然飘扬，眼神自信从容，"
            "随后缓缓收翼平稳轻盈地落回原位恢复标准正面站立。"
        ),
    },
    {
        "name": "drag",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6204,
        "prompt": (
            PREFIX + "高贵的白龙大小姐突然被拎起悬空在画面中央，威严受损：她双脚离地可爱地一前一后轻轻乱蹬，"
            "双手慌忙微张保持平衡，背后白紫龙翼急促地上下扑棱扇动，长发与龙尾乱晃，脸颊泛红、鼓起腮帮子露出有点傲娇奶凶的抗议表情，"
            "随后平稳落回原地整理仪态恢复标准正面站立。"
        ),
    },
    {
        "name": "catch",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6205,
        "prompt": (
            PREFIX + "白龙大小姐露出招牌般温暖可靠的微笑、紫色眼眸弯成温柔月牙，优雅地张开双臂向上迎接；"
            "画幅中上方缓缓落下一颗温暖明亮的淡金紫色小光团，她稳稳地用双手把小光团接住并温柔抱进怀里轻轻安抚，"
            "背后小龙翼开心舒展轻拍；随后小光团化作几粒细碎星光温柔消散，她微笑放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "hoard_gold",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6206,
        "prompt": (
            PREFIX + "巨龙本能觉醒：白龙大小姐身前空中凭空凝聚浮现四枚闪闪发光的金色小金币与亮晶晶星辉，"
            "她的紫水晶大眼瞬间亮起兴奋的星星光，嘴角扬起藏不住的开心笑容，双手欣喜地把浮空的金币拢到怀里轻轻数了数并护住，"
            "背后白紫龙翼和龙尾欢快摇摆；随后金币化作金色微光消散，她假装淡定地放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "tsundere",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6207,
        "prompt": (
            PREFIX + "豪门白龙前辈傲娇发作：她双手自信叉在纤细腰间，微微扬起下巴、傲娇地把头向侧面一偏轻哼一声，"
            "紫眼斜斜瞟向前方带着大小姐的娇傲神态，背后小龙翼神气地微张，但身后的白紫大龙尾巴却诚实地左右轻快摇晃暴露好心情；"
            "片刻后她回过头轻轻一笑放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "tail_pat",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6208,
        "prompt": (
            PREFIX + "白龙大小姐被戳得有点害羞恼怒，脸颊微红、鼓起腮帮子露出奶凶可爱的小表情，双手微微握拳垂在身侧，"
            "把身后厚实的白紫鳞尾绕出来用力却可爱地轻拍地面两下以示抗议，头顶呆毛跟着气鼓鼓地一抖一抖；"
            "随后她轻呼一口气平复情绪，乖乖把龙尾收垂回身后，恢复端庄标准正面站立。"
        ),
    },
    {
        "name": "hallucinate",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6209,
        "prompt": (
            PREFIX + "白龙大小姐一本正经胡说八道中：她神情极其端庄博学，竖起右手食指优雅地左右轻摇仿佛在认真讲授高深道理，"
            "嘴巴小幅一张一合侃侃而谈；然而她头顶偏上方安全区内却接连冒出两三个可爱的淡紫色歪斜问号与螺旋小气泡慢慢飘起；"
            "讲完后她自信眨眼，头顶问号气泡轻轻啵一声消散，放下右手恢复标准正面站立。"
        ),
    },
    {
        "name": "reset_card",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6210,
        "prompt": (
            PREFIX + "白龙大小姐从容优雅地抬起右手轻轻打了个响指，身前空中渐现一张发着淡紫白微光的半透明圆角重置卡片（上面有简洁环形刷新符号），"
            "卡片在她指尖轻点下优雅地原地旋转翻转一圈、散发出柔和微光，她微微歪头露出淡定从容的浅笑；"
            "随后重置卡片化作细碎紫白光点彻底消散，她放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "overload_slump",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6211,
        "prompt": (
            PREFIX + "白龙大小姐算力过载瞬间变成小笨龙：先是头顶呆毛僵直、额头上方冒出一小缕可爱的白色轻烟，眼神晕乎乎眯成委屈的圈圈，"
            "双翼无力耷拉下来，原地委屈地半蹲瘫坐在同一条地面线上轻晃两下脑袋；"
            "片刻后白烟消散，她深吸一口气慢慢重新站起身、抖抖白裙与龙翼打起精神，恢复标准正面站立。"
        ),
    },
    {
        "name": "preen_wings",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6212,
        "prompt": (
            PREFIX + "高贵白龙的优雅日常：她微微侧头看向自己身后的淡紫色龙翼，轻柔地舒展并抖顺左右两片薄翼，"
            "同时轻轻抬手抚过胸前垂落的一缕银白卷发，身后白紫鳞尾优雅地划出一个柔和弧度，眼中露出满足高贵的浅笑；"
            "整理完毕后收拢翅膀姿态端庄，恢复标准正面站立。"
        ),
    },
    {
        "name": "work_think",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6213,
        "prompt": (
            PREFIX + "远古智慧白龙进入深度推演：她右手优雅地轻托下巴、微微歪头凝神思索，紫色眼眸沉静专注；"
            "三颗柔亮的紫白色小星光点从无到有浮现在她头侧与肩旁安全区内，围绕她缓缓公转划出淡淡星轨；"
            "片刻后她眼神一亮轻轻点头露出胸有成竹的微笑，星光点缓缓消散，放下右手恢复标准正面站立。"
        ),
    },
    {
        "name": "work_busy",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6214,
        "prompt": (
            PREFIX + "白龙大小姐全速开启昂贵算力输出：背后白紫龙翼微微展开泛出柔和淡紫微光，她身前空中浮现两张半透明淡紫光纹悬浮光屏，"
            "她神情专注认真地用左右纤细小手在空中交替轻快点按、滑移编排光屏内容，银白长发微微飘动；"
            "处理完成后悬浮光屏化作微光点完全消散，她轻呼一口气垂落双手恢复标准正面站立。"
        ),
    },
    {
        "name": "work_review",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6215,
        "prompt": (
            PREFIX + "白龙前辈审视核对结果：她双手端庄地抱在胸前，身体极轻微地前倾、带着前辈的挑剔目光上下认真打量前方，"
            "先微微挑眉思索片刻、白紫龙尾尖有节奏地轻点，随后神情舒展露出认可满意的优雅微笑并轻轻点了两次头；"
            "最后松开双臂自然垂落，恢复标准正面站立。"
        ),
    },
    {
        "name": "bonk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6216,
        "prompt": (
            PREFIX + "白龙大小姐被撞得全身一震僵住，头顶呆毛直立抖动，头顶上方安全区内浮现三颗2D金色小星星缓慢绕圈旋转，"
            "脑袋左右晕乎乎晃了两下、露出委屈迷糊的表情；随后金星渐渐淡去消失，她抬起右手轻轻揉了揉额头、"
            "用力甩两下脑袋恢复清醒与端庄，放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "sleep_in",
        "start": FRONT_IMG,
        "end": SLEEP_IMG,
        "seed": 6217,
        "prompt": (
            PREFIX + "白龙大小姐渐渐困了：从标准正面站立开始，先优雅地抬手轻捂小嘴打一个可爱的小哈欠、揉一下惺忪的紫眼，"
            "随后在原地缓慢屈膝跪坐到同一条地面线上，轻柔地收拢白紫龙翼，把身后的白紫鳞尾绕进怀里紧紧抱住，"
            "缓缓闭上双眼露出安心香甜的睡颜，静止落入抱尾熟睡姿势，结尾与末帧完全重合。"
        ),
    },
    {
        "name": "sleep_loop",
        "start": SLEEP_IMG,
        "end": SLEEP_IMG,
        "seed": 6218,
        "prompt": (
            PREFIX + "白龙大小姐全程保持原地抱尾收翼闭眼熟睡的跪坐姿势，绝对不起身、不睁眼、不移位。"
            "她的胸口、肩膀与白色长裙随着均匀舒缓的呼吸极其轻柔地微微起伏，头顶呆毛、银白发尾与怀中龙尾尖"
            "随呼吸极微弱地轻动，神态安详恬静，无任何道具和文字，首尾两帧完全重合无缝循环。"
        ),
    },
    {
        "name": "sleep_out",
        "start": SLEEP_IMG,
        "end": FRONT_IMG,
        "seed": 6219,
        "prompt": (
            PREFIX + "白龙大小姐从抱尾收翼闭眼熟睡的跪坐姿势缓缓醒来：头顶呆毛与白紫龙翼先轻轻动了一下，"
            "她慢慢睁开惺忪的紫水晶大眼，松开怀里的白紫鳞尾，抬手轻揉眼睛并在原地平稳撑地优雅起身站直，"
            "舒展地伸一个小懒腰并轻抖龙翼，随后双手自然垂落恢复端庄清醒的标准正面站立姿态，结尾与末帧完全重合。"
        ),
    },
]


def process_v2(src_mp4: Path, locked_tx: dict | None, save_ref: Path | None = None) -> dict:
    s2_dir = V2_ROOT / "step02"
    s3_dir = V2_ROOT / "step03"
    s4_dir = V2_ROOT / "step04"
    pv_dir = V2_ROOT / "previews"
    for d in (s2_dir, s3_dir, s4_dir, pv_dir):
        d.mkdir(parents=True, exist_ok=True)

    stem = src_mp4.stem
    s2 = s2_dir / f"{stem}.webm"
    s3 = s3_dir / f"{stem}.webm"
    s4 = s4_dir / f"{stem}.webm"
    pv = pv_dir / f"{stem}_preview.png"

    print(f"[1/3] Chroma-keying {src_mp4.name} ...", flush=True)
    w, h, fps = post.chroma_key_video(src_mp4, s2)
    print(f"      -> {s2.name} ({w}x{h} @ {fps:.1f}fps, {s2.stat().st_size/1e6:.2f} MB)", flush=True)

    print(f"[2/3] Normalizing & encoding 640x360 VP9-alpha (locked={locked_tx is not None}) ...", flush=True)
    tx = post.normalize_and_encode_thumb(s2, s3, s4, w, h, locked_transform=locked_tx)
    if save_ref is not None:
        save_ref.write_text(json.dumps(tx, indent=2), encoding="utf-8")
    print(f"      -> {s4.name} ({s4.stat().st_size/1e6:.2f} MB, scale={tx['scale']})", flush=True)

    print(f"[3/3] Rendering preview contact sheet ...", flush=True)
    post.make_preview_sheet(s4, pv)
    print(f"      -> {pv}", flush=True)
    return tx


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    for sub in ("video", "step02", "step03", "step04", "previews", "workflows"):
        (V2_ROOT / sub).mkdir(parents=True, exist_ok=True)

    ref_meta_path = V2_ROOT / "step03" / "canonical_transform.json"
    locked_tx = json.loads(ref_meta_path.read_text(encoding="utf-8")) if ref_meta_path.exists() else None

    selected = CLIPS
    if args.only:
        wanted = set(args.only)
        selected = [c for c in CLIPS if c["name"] in wanted]

    todo = []
    for c in selected:
        out_webm = V2_ROOT / "step04" / f"{c['name']}.webm"
        if not args.force and out_webm.exists() and out_webm.stat().st_size > 100_000:
            print(f"SKIP {c['name']} (already ready: {out_webm.stat().st_size/1e6:.2f} MB)", flush=True)
        else:
            todo.append(c)

    if not todo:
        print("=== ALL V3 CLIPS ALREADY COMPLETE ===", flush=True)
        return 0

    proc = gen.ensure_comfy_running()
    t_all = time.time()
    try:
        for i, c in enumerate(todo, start=1):
            name = c["name"]
            print(f"\n========== V3 [{i}/{len(todo)}] {name} ==========", flush=True)
            mp4_dst = V2_ROOT / "video" / f"{name}.mp4"
            if args.force or not (mp4_dst.exists() and mp4_dst.stat().st_size > 100_000):
                wf = gen.build_flf2v_workflow(
                    name=f"v3_{name}",
                    prompt_text=c["prompt"],
                    start_image=c["start"],
                    end_image=c["end"],
                    width=832,
                    height=480,
                    length=81,
                    fps=16,
                    seed=c["seed"],
                    steps=4,
                    split_step=2,
                    shift=5.0,
                    cfg=1.0,
                )
                # Point workflow dump into v2/workflows & move resulting mp4 into v2/video
                (V2_ROOT / "workflows" / f"{name}_api.json").write_text(
                    json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                tmp_mp4 = gen.run_job(wf, f"v3_{name}")
                shutil.move(str(tmp_mp4), str(mp4_dst))
            else:
                print(f"Using existing {mp4_dst.name} for post-processing.", flush=True)

            if name == "idle" and locked_tx is None:
                locked_tx = process_v2(mp4_dst, locked_tx=None, save_ref=ref_meta_path)
                print(f"V3 canonical transform locked: {json.dumps(locked_tx)}", flush=True)
            else:
                process_v2(mp4_dst, locked_tx=locked_tx)
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()

    print(f"\n=== V3 BATCH COMPLETE ({len(todo)} clips in {(time.time() - t_all)/60:.1f} min) ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
