"""Batch generate all 16 GPT Dragon Girl animations on HP Workstation RTX A4000.

Keeps ComfyUI warm in memory across all clips so Wan2.2 GGUF + T5 + VAE stay loaded,
and applies a single canonical standing transform from `idle` to every clip so
standing, floating, dragging, and sleeping transitions have zero scale pop or jitter.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wan_clip as gen  # noqa: E402
import process_greenscreen as post  # noqa: E402

ROOT = Path(r"D:\ElseProj\WAN")
FRONT_IMG = "gpt-dragon-front-832x480.png"
SLEEP_IMG = "gpt-dragon-sleep-832x480.png"

PREFIX = (
    "固定机位，纯粹均匀的纯绿色绿幕背景（#00FF00），无阴影无渐变无地面线。"
    "画面正中央的Q版白发紫眼小龙娘保持清晰稳定的二次元赛璐璐线稿画风，人物比例与大小全程固定，"
    "动作全程保持在绿幕中央安全区内，绝不触碰或超出画面边缘，无镜头推拉晃动。"
)

CLIPS = [
    {
        "name": "turn",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4202,
        "prompt": (
            PREFIX + "小龙娘双脚原地轴心轻转，先轻盈地向左半转身展示侧脸、飘逸的白色长发、展开的淡紫小龙翼与微翘的龙尾巴，"
            "裙摆随着转身轻轻旋起，眼神灵动地朝侧面看了一眼，随后原地轻快转回正面，微笑眨眼恢复标准正面站立姿态。"
        ),
    },
    {
        "name": "drag",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4203,
        "prompt": (
            PREFIX + "小龙娘仿佛被轻轻拎起悬空在画面中央，双脚微离地面一前一后轻轻晃动，双手略微张开保持平衡，"
            "背后淡紫色小龙翼急促而可爱地上下扑棱扇动，白色长发、裙摆与淡紫龙尾随悬空轻晃，脸颊泛红、紫眼略带惊讶又乖巧，"
            "随后平稳轻盈地落回原位恢复标准正面站立姿态。"
        ),
    },
    {
        "name": "glide",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4204,
        "prompt": (
            PREFIX + "小龙娘原地轻盈地双脚微离地面悬浮起来，身体略微前倾呈优雅滑翔姿势，背后淡紫色小龙翼有节奏地舒展扇动，"
            "长长的白色波浪长发、白色裙摆飘带与淡紫色龙尾巴向后轻轻飘动，表情轻快开心，随后缓缓收翼平稳落回原地恢复标准正面站立。"
        ),
    },
    {
        "name": "bow",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4205,
        "prompt": (
            PREFIX + "小龙娘先温柔地微微欠身行礼，随后直起身抬起右手高高举到脸侧元气满满地左右摆手打招呼，"
            "紫色大眼弯成温暖可爱的笑眼，嘴角扬起开朗微笑，背后小龙翼和龙尾巴开心轻晃，头顶呆毛跟着轻颤，"
            "最后放下手臂恢复平静可爱的标准正面站立姿态。"
        ),
    },
    {
        "name": "spark",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4206,
        "prompt": (
            PREFIX + "小龙娘双手轻捧到胸前，腮帮可爱地微微一鼓，轻轻吐出三颗晶莹剔透的淡紫与暖金色半透明灵感光泡，"
            "光泡缓缓飘向她头顶偏前方，她睁大紫眼好奇又欣喜地抬头轻望，小龙翼轻扇一下；"
            "随后三颗光泡在画幅内轻轻绽开化作几粒细碎星光缓缓消散，画面干干净净，她放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "proud",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4207,
        "prompt": (
            PREFIX + "小龙娘双手自信地叉在腰间，微微挺起小胸脯轻轻抬头，露出得意又可爱的眯眼微笑，"
            "背后淡紫色小龙翼神气地展开轻拍两下，身后的淡紫龙尾巴欢快地左右高高摇摆，头顶呆毛得意地晃了晃，"
            "最后收敛笑容放下双手恢复标准正面站立姿态。"
        ),
    },
    {
        "name": "tailoops",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4208,
        "prompt": (
            PREFIX + "小龙娘身前凭空浮出两张小小的半透明淡紫发光卡片，她身后的淡紫龙尾巴不小心大幅度一甩把光卡扫得乱飞并化作细光点消散；"
            "她吓得头顶呆毛猛地一抖，双眼睁圆、脸颊泛红，双手慌慌张张地微微抬起摆了摆又轻捂脸颊露出不好意思的小表情，"
            "随后乖乖把尾巴收好垂回身侧，恢复标准正面站立姿态，无卡片残留。"
        ),
    },
    {
        "name": "recharge",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4209,
        "prompt": (
            PREFIX + "小龙娘把身后的淡紫色龙尾巴轻轻绕到身侧前方，双臂温柔地抱住软软的龙尾尖轻轻晃动并蹭了蹭脸颊，"
            "双眼舒服地微微闭起，背后小龙翼放松收拢，像在安静充电休息一样露出满足的浅笑；"
            "片刻后她神清气爽地睁开紫眼，松开尾巴让它自然垂回身后，恢复标准正面站立。"
        ),
    },
    {
        "name": "bonk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4210,
        "prompt": (
            PREFIX + "小龙娘原地全身猛地一震僵住，头顶呆毛直立抖动，头顶上方安全区内浮现三颗2D金色小星星缓慢绕圈旋转，"
            "脑袋左右晕乎乎地晃了两下、表情委屈迷糊；随后星星渐渐淡去消失，她抬起小手轻轻揉了揉额头、"
            "用力甩两下脑袋清醒过来，放下双手站直恢复标准正面站立，无星星残留。"
        ),
    },
    {
        "name": "orbit",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4211,
        "prompt": (
            PREFIX + "小龙娘进入认真思考状态：右手轻抬托住下巴、头部微微偏斜、紫色眼眸专注思索；"
            "三颗明亮柔和的淡紫白色小光点从无到有浮现在她头侧与肩旁安全区内，围绕她平缓优雅地公转划出淡淡光晕；"
            "片刻后她眼睛一亮轻轻点头露出想到好主意的微笑，三颗光点逐渐缩小淡化消散，她放下右手恢复标准正面站立。"
        ),
    },
    {
        "name": "prism",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4212,
        "prompt": (
            PREFIX + "小龙娘进入忙碌工作状态：她身前空中渐现三张小小的半透明淡紫白色悬浮光卡，"
            "她神情专注地用左右小手交替轻快地点按、拨动并整齐排列这些卡片，背后小龙翼也跟着轻轻微动帮忙节奏配合；"
            "整理完毕后三张悬浮光卡化作细微光点完全消散，她满意地呼一口气放下双手恢复标准正面站立。"
        ),
    },
    {
        "name": "guard",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 4213,
        "prompt": (
            PREFIX + "小龙娘进入仔细核对状态：双手自然交叠在身前，微微歪头专注地上下仔细端详前方，"
            "神情认真而沉静，小龙翼平稳轻展，尾巴尖缓慢轻点；确认无误后她安心地轻轻点了两次头、露出温和浅笑，"
            "随后双手自然垂落回身体两侧，恢复标准正面站立姿态。"
        ),
    },
    {
        "name": "sleep_in",
        "start": FRONT_IMG,
        "end": SLEEP_IMG,
        "seed": 4214,
        "prompt": (
            PREFIX + "小龙娘渐渐困了：从标准正面站立开始，先抬手轻捂小嘴打一个可爱的小哈欠、揉一下惺忪的紫眼，"
            "随后在原地缓慢屈膝蹲坐到同一条地面线上，轻柔地收拢淡紫小龙翼，将淡紫色龙尾巴绕到怀中紧紧抱住，"
            "缓缓闭上双眼露出安心香甜的睡颜，静止落入抱尾熟睡姿势，结尾与末帧完全重合。"
        ),
    },
    {
        "name": "sleep_loop",
        "start": SLEEP_IMG,
        "end": SLEEP_IMG,
        "seed": 4215,
        "prompt": (
            PREFIX + "小龙娘全程保持原地抱尾收翼闭眼熟睡的坐姿，绝对不起身、不睁眼、不移位。"
            "她的胸口、肩膀与白色裙摆随着均匀舒缓的深呼吸极其轻柔地微微起伏，头顶呆毛、几缕白色发尾与怀中龙尾巴尖"
            "随呼吸极微弱地轻轻颤动，神态安详恬静，无任何道具和文字，首尾两帧完全重合无缝循环。"
        ),
    },
    {
        "name": "sleep_out",
        "start": SLEEP_IMG,
        "end": FRONT_IMG,
        "seed": 4216,
        "prompt": (
            PREFIX + "小龙娘从抱尾收翼闭眼熟睡的坐姿缓缓醒来：头顶呆毛和小龙翼先轻轻动了一下，"
            "她慢慢睁开惺忪的紫色大眼，松开怀里的淡紫龙尾巴，抬手轻揉一下眼睛、在原地平稳撑地起身站直，"
            "舒展地伸一个小懒腰并抖抖小龙翼，随后双手自然垂落恢复清醒可爱的标准正面站立姿态，结尾与末帧完全重合。"
        ),
    },
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Only run specific clip names")
    parser.add_argument("--force", action="store_true", help="Regenerate even if step04 webm exists")
    args = parser.parse_args()

    ref_meta_path = ROOT / "step03" / "canonical_transform.json"
    idle_mp4 = ROOT / "video" / "idle.mp4"
    if not idle_mp4.exists():
        raise RuntimeError(f"Missing reference {idle_mp4}! Run idle first.")

    # Always ensure canonical_transform.json is written from idle (and idle step04 refreshed at CRF 26)
    print("=== Ensuring canonical transform from idle.mp4 ===", flush=True)
    locked_tx = post.process_one(idle_mp4, locked_transform=None, save_ref_meta=ref_meta_path)
    print(f"Canonical transform locked: {json.dumps(locked_tx)}", flush=True)

    selected = CLIPS
    if args.only:
        wanted = set(args.only)
        selected = [c for c in CLIPS if c["name"] in wanted]

    todo = []
    for c in selected:
        out_webm = ROOT / "step04" / f"{c['name']}.webm"
        if not args.force and out_webm.exists() and out_webm.stat().st_size > 100_000:
            print(f"SKIP {c['name']} (already ready: {out_webm.stat().st_size/1e6:.2f} MB)", flush=True)
        else:
            todo.append(c)

    if not todo:
        print("=== ALL REQUESTED CLIPS ALREADY COMPLETE ===", flush=True)
        return 0

    proc = gen.ensure_comfy_running()
    t_all = time.time()
    try:
        for i, c in enumerate(todo, start=1):
            name = c["name"]
            print(f"\n========== [{i}/{len(todo)}] {name} ==========", flush=True)
            mp4_path = ROOT / "video" / f"{name}.mp4"
            if args.force or not (mp4_path.exists() and mp4_path.stat().st_size > 100_000):
                wf = gen.build_flf2v_workflow(
                    name=name,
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
                mp4_path = gen.run_job(wf, name)
            else:
                print(f"Using existing {mp4_path.name} for post-processing.", flush=True)
            post.process_one(mp4_path, locked_transform=locked_tx)
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()

    print(f"\n=== BATCH COMPLETE ({len(todo)} clips in {(time.time() - t_all)/60:.1f} min) ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
