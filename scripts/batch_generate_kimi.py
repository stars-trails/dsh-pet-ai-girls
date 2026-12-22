"""Batch generate all 20 persona-driven ZipZipPipe Kimi-chan (kimi-moon) animations on HP Workstation.

Pipeline matches GPT-Dragon v3 / Claude-small / GLM-fox / Gemini-cat:
- 18 seamless WanFirstLastFrameToVideo clips (832x480, 81f @ 16fps, 4-step LightX2V)
- 1 seamless 2-part stitched signature clip `flute_play` (65f + 65f -> 195f / 8.12s @ 24fps)
- 1 dedicated WanImageToVideo (97f @ 16fps) refined collar-pendulum drag clip (240f / 10.00s @ 24fps)
- Canonical standing transform locked from idle (2160x1215, TARGET_HEIGHT=900, FEET_Y=1115)
- Exact monotonic quantile temporal tone-lock (delta ~0 RGB, zero transition flash)
- 640x360 VP9-Alpha CRF 26 @ 24fps + contact sheet previews
- Resumable: skips already-generated raw MP4s and final WebMs unless --force
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import requests
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN")
KIMI_DIR = ROOT / "kimi"
COMFY_DIR = ROOT / "ComfyUI_windows_portable"
COMFY_PY = COMFY_DIR / "python_embeded" / "python.exe"
COMFY_MAIN = COMFY_DIR / "ComfyUI" / "main.py"
COMFY_IN = COMFY_DIR / "ComfyUI" / "input"
COMFY_OUT = COMFY_DIR / "ComfyUI" / "output"
COMFY_URL = "http://127.0.0.1:8188"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
FFPROBE = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffprobe.exe")

FRONT_IMG = "kimi-front-832x480.png"
SLEEP_IMG = "kimi-sleep-832x480.png"
FLUTE_IMG = "kimi-flute-832x480.png"

GREEN_HUE_MIN = 72.0
GREEN_HUE_MAX = 165.0
HUE_FEATHER = 8.0
SAT_MIN = 0.20
VAL_MIN = 0.18
CANVAS_W = 2160
CANVAS_H = 1215
TARGET_HEIGHT = 900
FEET_Y = CANVAS_H - 100  # 1115
THUMB_W = 640
THUMB_H = 360
THUMB_FPS = 24
THUMB_CRF = 26

DEFAULT_NEG = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，水印，乱码文字，风格变化，画质差，低质量，"
    "JPEG压缩残留，残缺，多余的手指，畸形的手，畸形的脸，毁容，多余的笛子，发饰消失变形，瞳色突变，"
    "夸张大笑，呆萌大嘴，僵硬对称呆板裙摆，背景变色，背景出现杂物或阴影，人物漂移出画幅，人物放大缩小，镜头推拉晃动，切边"
)

DRAG_NEG = (
    "大睁圆眼，呆萌睁大眼睛，惊慌张大嘴，张嘴大叫，O型嘴，夸张表情，颜艺，满脸通红，害羞大哭，"
    "乱踢乱蹬，手舞足蹈，T字形张开双臂，站立不动，落回地面站直，发饰消失变形，"
    "色调艳丽，过曝，静态，细节模糊不清，字幕，水印，文字，风格变化，画质差，低质量，"
    "残缺，多余的手指，畸形的手，畸形的脸，背景变色，背景出现杂物或阴影，出现人手，出现鼠标光标，出现绳子，切边"
)

PREFIX = (
    "固定机位，纯粹均匀的纯绿色绿幕背景（#00FF00），无阴影无渐变无地面线。"
    "画面正中央的Q版清冷月光银发少女Kimi娘（银白渐浅冰蓝超长飘逸波浪长发、头顶白色蕾丝花边女仆头带、"
    "画面右侧头戴银色弯月黑三棱镜彩虹光束发饰与藏青K字音符蝴蝶结、清冷沉静的月光银紫蓝大眼与秀气微抿小嘴、"
    "白蕾丝立领配藏青K字彩虹领结、白褶灯笼袖衬衫配深藏青银链马甲、拂风飘逸的深藏青星空乐谱披肩、"
    "斜裁非对称前短后长半透明星纱外裙配起伏黑白琴键裙边与彩虹棱镜内衬、轻盈白色多层褶皱内裙、"
    "银色高音谱号与K字徽章腰链、左侧腰间斜挂银色长笛、白色连裤袜与藏青色蝴蝶结玛丽珍鞋）"
    "保持清晰稳定的精致二次元赛璐璐线稿画风与高冷空灵的月夜气质，头身比、发饰、非对称飘逸衣裙与大小全程固定，"
    "所有动作与月光星芒微光全程保持在绿幕中央安全区内，绝不触碰或超出画面边缘，无镜头推拉晃动。"
    "任何星芒光效、虹光、音符与发光卷轴小道具都从无到有自然凝聚出现，并在动作结束前彻底消散，末帧画面干净无残留。"
)

FLF2V_CLIPS = [
    {
        "name": "idle",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8301,
        "prompt": (
            PREFIX + "清冷月光银发Kimi娘保持原地优雅微错步正面站立，双脚不动。她平稳静谧地呼吸，"
            "半垂沉静的月光银紫蓝眼眸从容轻眨两次，秀气樱唇保持淡然微抿；"
            "超长银白冰蓝波浪长发、星空乐谱披肩与非对称星纱琴键裙摆仿佛被月夜微风轻拂般优雅飘动，"
            "右侧三棱镜彩虹发饰与腰间银色长笛泛起极柔和的月光微泽，首尾无缝回到标准清冷站立。"
        ),
    },
    {
        "name": "turn",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8302,
        "prompt": (
            PREFIX + "清冷优雅的Kimi娘双手轻轻虚提非对称星空琴键裙摆边缘，原地向左侧轻盈旋转一圈展示侧影与背面轮廓（背面白色发带蝴蝶结、星空乐谱披肩与半透明星纱长后摆），"
            "银白冰蓝超长波浪发丝、右侧三棱镜彩虹发饰与飘逸星纱裙摆随旋转划出空灵流畅的弧线，"
            "随后从容淡然地转回正面优雅站定，首尾无缝衔接。"
        ),
    },
    {
        "name": "walk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8303,
        "prompt": (
            PREFIX + "清冷月光Kimi娘略微朝向左前方迈开轻盈优雅的小碎步原地踱步漫行，"
            "白丝与藏青玛丽珍鞋有节奏地轻盈交替落步，灯笼白袖自然轻摆，"
            "超长银白冰蓝波浪发丝、星空披肩与斜裁非对称星纱琴键裙摆随步伐如月光般轻柔飘荡，"
            "神情沉静淡然，最后轻盈站定无缝回到正面微错步站立。"
        ),
    },
    {
        "name": "prism_beam",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8304,
        "prompt": (
            PREFIX + "清冷月光Kimi娘优雅地微微侧首，纤细右手轻抬拂过右侧头顶的黑三棱镜弯月发饰附近，"
            "三棱镜瞬间折射出一道晶莹纯净、柔和半透明的七彩彩虹光谱微光弧线与几颗细碎银色星芒在身前空中轻盈流转（全程稳稳留在绿幕安全区内绝不切边），"
            "她半垂的月光银紫蓝眼眸静静凝望虹光泛起一丝极淡的温柔笑意，"
            "随后彩虹光束与星尘彻底柔和消散，她优雅垂手回到清冷正面站立。"
        ),
    },
    {
        "name": "long_context",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8305,
        "prompt": (
            PREFIX + "清冷月光Kimi娘优雅抬起双手，一卷修长飘逸、半透明发光的银蓝月光乐谱与书页流光长卷在身前空中自然展开环绕（极简发光线条与细小音符，绝无乱码文字），"
            "她沉静从容地展现「200万字无损速读」的专注神态，月光银紫蓝眼眸清晰流畅地从左向右快速阅览吸收海量信息，银白长发与星纱裙摆随气流轻扬，"
            "随后双手轻盈一合将整卷发光长卷优雅收束成一颗细小月光星芒并彻底消散，她淡然轻颔首回到正面站立。"
        ),
    },
    {
        "name": "agent_swarm",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8306,
        "prompt": (
            PREFIX + "清冷优雅的Kimi娘右手灵巧地从左侧腰间轻轻执起银色长笛当作指挥棒微举于肩侧，左手纤细掌心朝上轻抬于胸前从容指挥，"
            "四五颗精致小巧、柔和发光的冰蓝色与银白色星光月影光球（象征Agent集群）在身周安全区内自然浮现，随她流畅优雅的指挥节拍整齐同步地划出星轨律动，"
            "她神情沉静笃定、微合长睫又缓缓睁开尽显指挥大师般的清冷风范，"
            "随后所有星光光球化作星尘彻底消散，她从容将银色长笛放回左侧腰间无缝回到正面站立。"
        ),
    },
    {
        "name": "web_search",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8327,
        "prompt": (
            PREFIX + "清冷月光Kimi娘优雅抬起右手，一枚精致纤细、柔和半透明的纯银白色月相星盘检索细线光环在她身前空中自然凝聚展开（极细银白微光，不改变衣服深藏青本色，绝无文字乱码），"
            "银白光环内几枚细小月光星点轻盈旋转交汇锁定目标，她清冷沉静的银紫蓝眼眸专注审视片刻，"
            "随即露出一丝克制满意的微颔首，轻拂指尖让银白月相星盘彻底消散，从容垂手回到正面站立。"
        ),
    },
    {
        "name": "curtsy",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8308,
        "prompt": (
            PREFIX + "清冷优雅的Kimi娘双手轻盈拈起斜裁非对称星空琴键外裙两侧裙摆，"
            "右脚优雅轻撤半步缓缓屈膝行了一个端庄空灵的月夜女仆提裙礼，银白冰蓝波浪长发与半透明星纱裙摆如月华般柔顺舒展，"
            "她微微低眉含着一丝清淡温柔的礼貌浅笑，随后优雅轻盈地起身站直松开裙摆，无缝回到标准正面站立。"
        ),
    },
    {
        "name": "greet",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8309,
        "prompt": (
            PREFIX + "清冷月光Kimi娘略微优雅颔首，纤细右手轻抬至肩前从容轻缓地向你挥手致意，"
            "沉静的月光银紫蓝眼眸柔和了一分，秀气樱唇弯起极淡极温柔的一抹月光浅笑，一两枚细小银色月光星芒在指尖微闪随即消散，"
            "银白冰蓝长发与星空披肩随微风轻拂，随后她优雅放下手无缝回到清冷正面站立。"
        ),
    },
    {
        "name": "bonk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8310,
        "prompt": (
            PREFIX + "清冷的Kimi娘仿佛头顶被轻轻敲了一下，身姿微微一颤略向后缩，白色蕾丝女仆头带与右侧三棱镜弯月发饰轻轻晃动，"
            "她轻蹙秀眉、眼底掠过一丝清冷又可爱的委屈微嗔，纤细小手轻轻抬起护住头顶蕾丝头带与三棱镜发饰，"
            "随即轻吸一口气迅速抚平鬓边银白长发、重新恢复高冷淡然的仪态，无缝回到标准正面站立。"
        ),
    },
    {
        "name": "sulk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8311,
        "prompt": (
            PREFIX + "清冷的Kimi娘微微偏过小脑袋、白皙纤细的双臂优雅轻拢抱在深藏青银链马甲胸前，"
            "半垂的月光银紫蓝眼眸悄悄向斜旁淡淡瞥来一眼，秀气小嘴极轻微地抿起一丝克制高冷的小别扭，"
            "银白冰蓝波浪长发与非对称星纱裙摆轻轻一摆，片刻后她悄然轻叹松开双臂转回正面，无缝回到清冷站立。"
        ),
    },
    {
        "name": "sleepy_nod",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8312,
        "prompt": (
            PREFIX + "深夜月色下的Kimi娘原地站立着渐渐染上一丝清冷倦意，长睫微垂、月光银紫蓝眼眸缓缓半阖，"
            "小脑袋轻轻向前点了一下差点打盹，纤细右手立刻礼貌抬起轻掩唇边克制地打了个极轻巧的小哈欠，"
            "随即清醒过来轻轻眨眼整理一下星空乐谱披肩与银白长发，无缝回到清冷端庄的正面站立。"
        ),
    },
    {
        "name": "work_think",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8313,
        "prompt": (
            PREFIX + "清冷月光Kimi娘纤细右手食指优雅轻点下巴，微微侧首进入静谧深邃的思考状态，"
            "身侧空中自然浮现一两枚极细小精致的银白色弯月与星轨几何微光缓缓流转，她沉静的月光银紫蓝眼眸专注推演，"
            "随后星轨微光彻底柔和消散，她笃定而从容地轻点一下头放下手，无缝回到标准正面站立。"
        ),
    },
    {
        "name": "work_code",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8314,
        "prompt": (
            PREFIX + "清冷月光Kimi娘双手优雅轻抬至身前，一排柔和半透明的冰蓝与银白月光星辰虚拟琴键光影在指尖下方自然凝聚（极简发光按键无乱码文字），"
            "她神情冷静专注，纤细十指如弹奏月光钢琴般流畅轻盈地高速敲击编织代码，银白冰蓝长发与非对称星纱裙摆随气流微扬，"
            "随后星辰光影收束彻底消散，她优雅垂手无缝回到正面站立。"
        ),
    },
    {
        "name": "work_review",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 8315,
        "prompt": (
            PREFIX + "清冷月光Kimi娘双手在身前优雅虚托起一页柔和半透明的银蓝星辉乐谱与文稿光幕（极简清晰发光横线与细小星点，绝无乱码文字），"
            "沉静的月光银紫蓝眼眸冷静细致地从左到右逐行审阅核对，随后纤细手指轻拂将光幕化作星尘彻底消散，"
            "她淡然轻颔首表示核验无误，从容垂手回到标准正面站立。"
        ),
    },
    {
        "name": "sleep_in",
        "start": FRONT_IMG,
        "end": SLEEP_IMG,
        "seed": 8316,
        "prompt": (
            PREFIX + "清冷月光Kimi娘夜意渐浓，缓缓阖上沉静的月光银紫蓝眼眸，双腿并拢轻盈优雅地屈膝缓缓蜷坐下来，"
            "纤细双手温柔乖巧地交叠轻放在膝前，超长银白冰蓝波浪长发、深藏青星空披肩与非对称星纱琴键裙摆如月光薄纱般在身侧柔顺铺展，"
            "头微微轻靠肩侧，最终安稳蜷坐进入宁静空灵的月夜熟睡姿势。"
        ),
    },
    {
        "name": "sleep_loop",
        "start": SLEEP_IMG,
        "end": SLEEP_IMG,
        "seed": 8317,
        "prompt": (
            PREFIX + "清冷月光Kimi娘保持闭目蜷坐、双手轻叠在膝前安睡的静谧姿势，无任何文字无气泡无Zzz。"
            "她的肩膀、交叠的小手与身侧铺展的星空琴键裙摆随着平稳舒缓的呼吸极其轻柔地微微起伏，"
            "银白冰蓝长发梢与蕾丝衣摆微不可察地轻拂，神态空灵安详，全程保持静止熟睡并无缝回到起始睡姿。"
        ),
    },
    {
        "name": "sleep_out",
        "start": SLEEP_IMG,
        "end": FRONT_IMG,
        "seed": 8318,
        "prompt": (
            PREFIX + "安详蜷坐熟睡的清冷月光Kimi娘长睫轻颤，缓缓睁开澄澈沉静的月光银紫蓝眼眸轻轻眨了两下清醒过来，"
            "她轻盈优雅地舒展膝盖从容起身站直，双手轻扶整理斜裁星空琴键裙摆，银白冰蓝超长波浪发丝与星纱披肩顺滑垂落飘动，"
            "无缝恢复清冷空灵的标准正面微错步站立。"
        ),
    },
]

FLUTE_IN_PROMPT = (
    PREFIX + "清冷空灵的月光Kimi娘优雅地将纤细双手抬起，从容执起修长精致的银色长笛横向贴至唇边、笛身优雅伸向画面左侧，"
    "双手指尖轻柔按在银色长笛笛孔上，微微侧首垂眸、缓缓轻阖起沉静的月光银紫蓝眼眸开始吹奏《无声月面》的静谧旋律，"
    "一两枚极其纤细柔和的银白色月光音符星尘自笛身轻盈逸出飘散（保持在安全区内绝不遮脸不切边），"
    "超长银白冰蓝波浪长发、深藏青星空披肩与斜裁半透明星纱琴键裙摆在月夜微风中优雅飘拂，最终定格在闭目优雅横吹银色长笛的唯美姿势。"
)

FLUTE_OUT_PROMPT = (
    PREFIX + "正在优雅闭目横向吹奏银色长笛的清冷月光Kimi娘，纤细手指沿着银色长笛优雅轻按收尾最后一个悠扬尾音，"
    "身周细微的银白色月光音符微光如星尘般彻底柔和消散，她缓缓睁开清冷沉静的月光银紫蓝眼眸，"
    "从容优雅地放下银色长笛并顺滑收归身侧，轻拂微扬的银白冰蓝波浪长发与飘逸星纱裙摆，无缝恢复端庄清冷的标准正面微错步站立。"
)

DRAG_PROMPT = (
    "纯正#00FF00绿幕背景，精致二次元日系Q版清冷月光银发少女Kimi娘动画。"
    "画面中央的Kimi娘（银白渐浅冰蓝超长飘逸波浪长发、白色蕾丝花边女仆头带、右侧银色弯月黑三棱镜彩虹光束发饰与藏青K字音符蝴蝶结、"
    "清冷月光银紫蓝大眼、白蕾丝立领藏青K字领结、白褶灯笼袖衬衫与深藏青银链马甲、星空乐谱披肩、斜裁非对称半透明星纱琴键裙摆配彩虹内衬、左侧腰间银色长笛、白丝与藏青玛丽珍鞋）"
    "被无形力量轻轻拎住后领口悬空提离地面，面对捉弄依然保持高冷空灵的优雅姿态："
    "她的眼型全程保持原画中半垂沉静的月光银紫蓝大眼（绝对不要睁大圆眼，不要呆萌惊慌），"
    "悬空后长睫轻颤、向斜上方淡淡瞥来一丝克制清冷的微嗔目光；秀气樱唇始终淡然轻抿（绝不张大嘴），脸颊仅有极淡微不可察的凉意薄红。"
    "仪态端庄轻盈：她不乱踢腿也不乱扑腾，纤细双手乖巧优雅地轻收交叠在藏青马甲胸前，双脚藏青玛丽珍鞋并拢、脚尖向下轻垂悬空；"
    "超长银白冰蓝波浪长发、星空乐谱披肩与非对称半透明星纱裙摆在空中随轻柔晃动如月光薄纱般飘拂。"
    "全程优雅悬空轻晃直到结束，绝对不要落回地面站直。纯绿背景干净无阴影无手部无道具，人物完整留在绿幕内不切边。"
)


def ensure_comfy_running() -> subprocess.Popen | None:
    try:
        r = requests.get(f"{COMFY_URL}/system_stats", timeout=2)
        if r.status_code == 200:
            print("ComfyUI already running.", flush=True)
            return None
    except Exception:
        pass
    print("Launching ComfyUI server...", flush=True)
    log_out = open(ROOT / "comfy_run_stdout.log", "w", encoding="utf-8")
    log_err = open(ROOT / "comfy_run_stderr.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [
            str(COMFY_PY), "-s", str(COMFY_MAIN),
            "--listen", "127.0.0.1", "--port", "8188",
            "--windows-standalone-build", "--lowvram", "--reserve-vram", "1.5",
        ],
        cwd=str(COMFY_DIR),
        stdout=log_out,
        stderr=log_err,
    )
    for i in range(60):
        time.sleep(2)
        if proc.poll() is not None:
            raise RuntimeError(f"ComfyUI exited early with code {proc.returncode}")
        try:
            r = requests.get(f"{COMFY_URL}/system_stats", timeout=2)
            if r.status_code == 200:
                print(f"ComfyUI ready in {(i + 1) * 2}s.", flush=True)
                return proc
        except Exception:
            pass
    raise RuntimeError("Timed out waiting for ComfyUI to start.")


def build_workflow(
    name: str,
    prompt_text: str,
    start_image: str,
    end_image: str | None,
    negative_text: str,
    length: int = 81,
    seed: int = 8301,
) -> dict:
    wf: dict = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"}},
        "2": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"}},
        "3": {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "model": ["1", 0],
                "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
                "strength_model": 1.0,
            },
        },
        "4": {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "model": ["2", 0],
                "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
                "strength_model": 1.0,
            },
        },
        "5": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["3", 0], "shift": 5.0}},
        "6": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["4", 0], "shift": 5.0}},
        "7": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"},
        },
        "8": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt_text, "clip": ["7", 0]}},
        "10": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_text, "clip": ["7", 0]}},
        "11": {"class_type": "LoadImage", "inputs": {"image": start_image}},
    }
    if end_image is not None:
        wf["12"] = {"class_type": "LoadImage", "inputs": {"image": end_image}}
        wf["13"] = {
            "class_type": "WanFirstLastFrameToVideo",
            "inputs": {
                "positive": ["9", 0],
                "negative": ["10", 0],
                "vae": ["8", 0],
                "width": 832,
                "height": 480,
                "length": length,
                "batch_size": 1,
                "start_image": ["11", 0],
                "end_image": ["12", 0],
            },
        }
    else:
        wf["13"] = {
            "class_type": "WanImageToVideo",
            "inputs": {
                "positive": ["9", 0],
                "negative": ["10", 0],
                "vae": ["8", 0],
                "width": 832,
                "height": 480,
                "length": length,
                "batch_size": 1,
                "start_image": ["11", 0],
            },
        }

    wf["14"] = {
        "class_type": "KSamplerAdvanced",
        "inputs": {
            "model": ["5", 0],
            "add_noise": "enable",
            "noise_seed": seed,
            "steps": 4,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "simple",
            "positive": ["13", 0],
            "negative": ["13", 1],
            "latent_image": ["13", 2],
            "start_at_step": 0,
            "end_at_step": 2,
            "return_with_leftover_noise": "enable",
        },
    }
    wf["15"] = {
        "class_type": "KSamplerAdvanced",
        "inputs": {
            "model": ["6", 0],
            "add_noise": "disable",
            "noise_seed": seed,
            "steps": 4,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "simple",
            "positive": ["13", 0],
            "negative": ["13", 1],
            "latent_image": ["14", 0],
            "start_at_step": 2,
            "end_at_step": 4,
            "return_with_leftover_noise": "disable",
        },
    }
    wf["16"] = {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["8", 0]}}
    wf["17"] = {"class_type": "CreateVideo", "inputs": {"images": ["16", 0], "fps": 16}}
    wf["18"] = {
        "class_type": "SaveVideo",
        "inputs": {"video": ["17", 0], "filename_prefix": f"wan_pet/kimi_{name}", "format": "mp4", "codec": "auto"},
    }
    return wf


def run_comfy_job(wf: dict, out_mp4: Path, name: str) -> Path:
    wf_path = KIMI_DIR / "workflows" / f"{name}_api.json"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")

    r = requests.post(f"{COMFY_URL}/prompt", json={"prompt": wf}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rejected {name} ({r.status_code}): {r.text}")
    prompt_id = r.json()["prompt_id"]
    print(f"  Queued kimi/{name} (prompt_id={prompt_id})...", flush=True)

    t0 = time.time()
    while True:
        time.sleep(3)
        h = requests.get(f"{COMFY_URL}/history/{prompt_id}", timeout=15).json()
        if prompt_id in h:
            entry = h[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI error on {name}: {json.dumps(status, ensure_ascii=False)}")
            outputs = entry.get("outputs", {})
            video_file = None
            for node_out in outputs.values():
                for key in ("images", "videos", "gifs"):
                    for item in node_out.get(key, []):
                        fn = item.get("filename", "")
                        sub = item.get("subfolder", "")
                        if fn.endswith((".mp4", ".webm", ".mkv")):
                            video_file = COMFY_OUT / sub / fn
                            break
            if not video_file or not video_file.exists():
                cands = sorted((COMFY_OUT / "wan_pet").glob(f"kimi_{name}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
                if cands:
                    video_file = cands[0]
            if not video_file or not video_file.exists():
                raise RuntimeError(f"Output video not found for {name}")
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video_file, out_mp4)
            print(f"  Generated {out_mp4.name} ({out_mp4.stat().st_size / 1e6:.2f} MB) in {time.time() - t0:.1f}s", flush=True)
            return out_mp4
        elapsed = time.time() - t0
        if int(elapsed) % 60 < 3:
            print(f"    still running {name} ({elapsed:.0f}s)...", flush=True)


def probe_video(video: Path) -> tuple[int, int, float]:
    out = subprocess.check_output(
        [FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", str(video)],
        text=True, encoding="utf-8",
    )
    info = json.loads(out)["streams"][0]
    w, h = int(info["width"]), int(info["height"])
    num, den = info["r_frame_rate"].split("/")
    return w, h, (float(num) / float(den) if float(den) else 24.0)


def rgb_to_hsv(frame: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = frame[..., 0].astype(np.float32) / 255.0
    g = frame[..., 1].astype(np.float32) / 255.0
    b = frame[..., 2].astype(np.float32) / 255.0
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    delta = mx - mn
    nz = delta > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        sd = np.where(nz, delta, 1.0)
        hr = 60.0 * (((g - b) / sd) % 6.0)
        hg = 60.0 * (((b - r) / sd) + 2.0)
        hb = 60.0 * (((r - g) / sd) + 4.0)
    hue = np.where((mx == r) & nz, hr, np.where((mx == g) & nz, hg, np.where((mx == b) & nz, hb, 0.0)))
    sat = np.where(mx > 0, delta / np.maximum(mx, 1e-6), 0.0)
    return hue, sat, mx


def despill_green(frame: np.ndarray, alpha_f: np.ndarray) -> np.ndarray:
    out = frame.astype(np.float32).copy()
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    max_rb = np.maximum(r, b)
    excess_g = np.maximum(0.0, g - max_rb)
    edge_zone = (alpha_f < 0.99) | (excess_g > 15.0)
    out[..., 1] = np.clip(np.where(edge_zone, g - excess_g * 0.92, g), 0, 255)
    return out.astype(np.uint8)


def rgb_to_yuv420(frame: np.ndarray, w: int, h: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = frame[..., 0].astype(np.float32)
    g = frame[..., 1].astype(np.float32)
    b = frame[..., 2].astype(np.float32)
    y = np.clip(16 + 0.257 * r + 0.504 * g + 0.098 * b, 16, 235).astype(np.uint8)
    u = np.clip(128 - 0.148 * r - 0.291 * g + 0.439 * b, 16, 240)
    v = np.clip(128 + 0.439 * r - 0.368 * g - 0.071 * b, 16, 240)
    u = u.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3)).astype(np.uint8)
    v = v.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3)).astype(np.uint8)
    return y, u, v


def chroma_key_mp4(src: Path, dst: Path) -> tuple[int, int, float]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    w, h, fps = probe_video(src)
    w2, h2 = (w // 2) * 2, (h // 2) * 2
    raw = subprocess.check_output([
        FFMPEG, "-loglevel", "error", "-i", str(src),
        "-vf", f"scale={w2}:{h2}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    n = len(raw) // (w2 * h2 * 3)
    frames = np.frombuffer(raw, np.uint8).reshape(n, h2, w2, 3)

    lo, hi = GREEN_HUE_MIN - HUE_FEATHER, GREEN_HUE_MAX + HUE_FEATHER
    p2 = subprocess.Popen(
        [FFMPEG, "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{w2}x{h2}", "-r", f"{fps:.4f}", "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "22", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", str(dst)],
        stdin=subprocess.PIPE,
    )
    for i in range(n):
        f = frames[i]
        hue, sat, val = rgb_to_hsv(f)
        in_hue = np.clip((hue - lo) / HUE_FEATHER, 0.0, 1.0) * np.clip((hi - hue) / HUE_FEATHER, 0.0, 1.0)
        sat_ramp = np.clip((sat - (SAT_MIN - 0.06)) / 0.12, 0.0, 1.0)
        val_ok = (val >= VAL_MIN).astype(np.float32)
        alpha_f = 1.0 - in_hue * sat_ramp * val_ok
        hard = ndimage.binary_opening(alpha_f > 0.5, iterations=1)
        alpha_f = np.where(hard | (alpha_f > 0.08), alpha_f, 0.0)
        clean = despill_green(f, alpha_f)
        a_u8 = np.clip(alpha_f * 255.0, 0, 255).astype(np.uint8)
        y, u, v = rgb_to_yuv420(clean, w2, h2)
        p2.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + a_u8.tobytes())
    p2.stdin.close()
    if p2.wait() != 0:
        raise RuntimeError(f"chroma_key failed for {src.name}")
    return w2, h2, fps


def measure_standing_transform(step02_webm: Path, src_w: int, src_h: int) -> dict:
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9",
        "-i", str(step02_webm), "-frames:v", "5", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    n = len(raw) // (src_w * src_h * 4)
    arr = np.frombuffer(raw, np.uint8).reshape(n, src_h, src_w, 4)
    med_xs, heights, max_ys = [], [], []
    for i in range(n):
        ys, xs = np.where(arr[i, :, :, 3] > 20)
        if len(xs):
            med_xs.append(float(np.median(xs)))
            heights.append(int(ys.max() - ys.min() + 1))
            max_ys.append(int(ys.max()))
    height = sum(heights) / len(heights)
    max_y = sum(max_ys) / len(max_ys)
    center_x = sum(med_xs) / len(med_xs)
    scale = TARGET_HEIGHT / height
    return {
        "src_w": src_w,
        "src_h": src_h,
        "height": round(height, 2),
        "max_y": round(max_y, 2),
        "center_x": round(center_x, 2),
        "scale": round(scale, 6),
        "scaled_w": int(src_w * scale) // 2 * 2,
        "scaled_h": int(src_h * scale) // 2 * 2,
        "overlay_x": round(CANVAS_W / 2 - center_x * scale, 2),
        "overlay_y": round(FEET_Y - max_y * scale, 2),
    }


def normalize_step03(step02: Path, step03: Path, tx: dict, is_drag_pendulum: bool = False) -> None:
    step03.parent.mkdir(parents=True, exist_ok=True)
    if not is_drag_pendulum:
        fc = (
            f"color=c=black@0:s={CANVAS_W}x{CANVAS_H}:r={THUMB_FPS}[bg];"
            f"[0:v]fps={THUMB_FPS},scale={tx['scaled_w']}:{tx['scaled_h']}:flags=lanczos[sc];"
            f"[bg][sc]overlay={tx['overlay_x']:.1f}:{tx['overlay_y']:.1f}:shortest=1,format=yuva420p[v]"
        )
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(step02),
             "-filter_complex", fc, "-map", "[v]", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
             "-crf", "24", "-b:v", "0", "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an", str(step03)],
            check=True,
        )
        return

    sc_w, sc_h = int(tx["scaled_w"]), int(tx["scaled_h"])
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(step02),
        "-vf", f"fps={THUMB_FPS},scale={sc_w}:{sc_h}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = sc_w * sc_h * 4
    src_n = len(raw) // frame_size
    target_n = int(round(10.0 * THUMB_FPS))
    turn_pad = 8
    fwd_end = src_n - 1
    fwd_linear = list(range(0, fwd_end - turn_pad))
    arc_len = turn_pad * 2 + 1
    arc = [int(round((fwd_end - turn_pad) + turn_pad * math.sin(math.pi * k / (arc_len - 1)))) for k in range(arc_len)]
    need_rev = max(0, target_n - len(fwd_linear) - len(arc))
    rev_start = fwd_end - turn_pad - 1
    rev_end = max(36, rev_start - need_rev + 1)
    rev = [int(round(rev_start + (rev_end - rev_start) * (k / max(1, need_rev - 1)))) for k in range(need_rev)]
    timeline = (fwd_linear + arc + rev)[:target_n]

    ox, oy = int(round(tx["overlay_x"])), int(round(tx["overlay_y"]))
    pivot_x, pivot_y, max_lift_px = CANVAS_W / 2.0, 430.0, 58.0

    p3 = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{CANVAS_W}x{CANVAS_H}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an", str(step03)],
        stdin=subprocess.PIPE,
    )
    for i, src_idx in enumerate(timeline):
        t = i / float(THUMB_FPS)
        ease = 1.0 - math.exp(-((t / 0.28) ** 2))
        omega = 2.0 * math.pi / 2.20
        amp = 4.6 + 3.4 * math.exp(-t / 6.5)
        angle_deg = ease * amp * math.sin(omega * t)
        bob = 6.0 * (1.0 - math.cos(2.0 * omega * t)) * 0.5
        lift_y = ease * (max_lift_px + bob)
        arr = np.frombuffer(raw[src_idx * frame_size:(src_idx + 1) * frame_size], np.uint8).reshape(sc_h, sc_w, 4)
        src_img = Image.fromarray(arr, mode="RGBA")
        canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        canvas.paste(src_img, (ox, int(round(oy - lift_y))))
        if abs(angle_deg) > 0.05:
            canvas = canvas.rotate(angle_deg, resample=Image.BICUBIC, expand=False, center=(pivot_x, pivot_y - lift_y))
        p3.stdin.write(canvas.tobytes())
    p3.stdin.close()
    if p3.wait() != 0:
        raise RuntimeError("step03 pendulum drag failed")


def stitch_step03_pair(s3_in: Path, s3_out: Path, s3_combined: Path) -> None:
    """Concatenate flute_in + flute_out (dropping 1 duplicate middle frame) into one seamless step03 VP9-Alpha."""
    w, h = CANVAS_W, CANVAS_H
    fsize = w * h * 4

    def decode_rgba(path: Path) -> list[bytes]:
        raw = subprocess.check_output([
            FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(path),
            "-f", "rawvideo", "-pix_fmt", "rgba", "-",
        ])
        n = len(raw) // fsize
        return [raw[i * fsize:(i + 1) * fsize] for i in range(n)]

    f_in = decode_rgba(s3_in)
    f_out = decode_rgba(s3_out)
    frames = f_in + f_out[1:]
    print(f"  Stitching flute_play: {len(f_in)} + {len(f_out) - 1} = {len(frames)} frames ({len(frames)/THUMB_FPS:.2f}s)", flush=True)

    p = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an", str(s3_combined)],
        stdin=subprocess.PIPE,
    )
    for fr in frames:
        p.stdin.write(fr)
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("Failed to stitch flute_play step03")


def tone_locked_step04(step03: Path, step04: Path, stem: str) -> None:
    step04.parent.mkdir(parents=True, exist_ok=True)
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(step03),
        "-vf", f"scale={THUMB_W}:{THUMB_H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = THUMB_W * THUMB_H * 4
    n = len(raw) // frame_size
    arr = np.frombuffer(raw, np.uint8).reshape(n, THUMB_H, THUMB_W, 4)

    pcts = [5, 18, 45, 75, 92]
    qs = np.zeros((n, 3, len(pcts)), dtype=np.float64)
    for i in range(n):
        rgb = arr[i, :, :, :3]
        a = arr[i, :, :, 3]
        mask = a > 220
        if mask.sum() < 400:
            mask = a > 180
        px = rgb[mask]
        for c in range(3):
            qs[i, c] = np.percentile(px[:, c], pcts)

    ref = qs[0].copy()
    qs_sm = qs.copy()
    for c in range(3):
        for k in range(len(pcts)):
            qs_sm[:, c, k] = ndimage.gaussian_filter1d(qs[:, c, k], sigma=3.0, mode="nearest")
    ramp = np.minimum(1.0, np.arange(n) / 3.0)[:, None, None]
    qs_eff = ref[None, :, :] + (qs_sm - ref[None, :, :]) * ramp

    lum_delta = qs_eff.mean(axis=1, keepdims=True) - ref.mean(axis=0, keepdims=True)[None, :, :]
    chan_delta = np.clip(qs_eff - ref[None, :, :], lum_delta - 6.0, lum_delta + 6.0)
    qs_eff = ref[None, :, :] + chan_delta

    p_out = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{THUMB_W}x{THUMB_H}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(THUMB_CRF), "-b:v", "0",
         "-auto-alt-ref", "0", "-row-mt", "1", "-r", str(THUMB_FPS), "-an", str(step04)],
        stdin=subprocess.PIPE,
    )
    xs_grid = np.arange(256, dtype=np.float64)
    for i in range(n):
        rgb = arr[i, :, :, :3].copy()
        alpha = arr[i, :, :, 3]
        for c in range(3):
            xp = np.concatenate([[0.0], qs_eff[i, c], [255.0]])
            fp = np.concatenate([[0.0], ref[c], [255.0]])
            for k in range(1, len(xp)):
                if xp[k] <= xp[k - 1]:
                    xp[k] = xp[k - 1] + 0.5
            lut = np.clip(np.round(np.interp(xs_grid, xp, fp)), 0, 255).astype(np.uint8)
            rgb[..., c] = lut[rgb[..., c]]
        y, u, v = rgb_to_yuv420(rgb, THUMB_W, THUMB_H)
        p_out.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + alpha.tobytes())
    p_out.stdin.close()
    if p_out.wait() != 0:
        raise RuntimeError(f"step04 tone-lock failed for {stem}")


def make_preview_sheet(webm_path: Path, out_png: Path, num_frames: int = 8) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(webm_path),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = THUMB_W * THUMB_H * 4
    total = len(raw) // frame_size
    if total == 0:
        return
    indices = np.linspace(0, total - 1, min(num_frames, total), dtype=int)
    cols = 4
    rows = (len(indices) + cols - 1) // cols
    sheet = Image.new("RGB", (THUMB_W * cols, THUMB_H * rows), (32, 34, 42))
    yy, xx = np.mgrid[0:THUMB_H, 0:THUMB_W]
    chk = (((xx // 16) + (yy // 16)) % 2 == 0)
    bg = np.where(chk[..., None], np.array([42, 46, 56], np.uint8), np.array([30, 33, 41], np.uint8))
    for i, idx in enumerate(indices):
        arr = np.frombuffer(raw[idx * frame_size:(idx + 1) * frame_size], np.uint8).reshape(THUMB_H, THUMB_W, 4)
        a = arr[..., 3:4].astype(np.float32) / 255.0
        comp = (arr[..., :3].astype(np.float32) * a + bg.astype(np.float32) * (1.0 - a)).astype(np.uint8)
        r, c = divmod(i, cols)
        sheet.paste(Image.fromarray(comp), (c * THUMB_W, r * THUMB_H))
    sheet.save(out_png, "PNG")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Only process specific clip names (including flute_play)")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--skip-missing-keyframes", action="store_true", help="Skip clips whose start/end keyframe is not yet present")
    args = parser.parse_args()

    available_imgs = set()
    for fn in (FRONT_IMG, SLEEP_IMG, FLUTE_IMG):
        src = KIMI_DIR / "assets" / fn
        if src.exists():
            shutil.copy2(src, COMFY_IN / fn)
            available_imgs.add(fn)

    all_jobs = []
    for c in FLF2V_CLIPS:
        all_jobs.append({**c, "length": 81, "neg": DEFAULT_NEG, "is_drag": False})
    all_jobs.append({
        "name": "drag",
        "start": FRONT_IMG,
        "end": None,
        "seed": 8319,
        "length": 97,
        "prompt": DRAG_PROMPT,
        "neg": DRAG_NEG,
        "is_drag": True,
    })

    want_flute = (not args.only) or ("flute_play" in set(args.only))
    jobs = [j for j in all_jobs if j["name"] in set(args.only)] if args.only else all_jobs

    if args.skip_missing_keyframes:
        filtered = []
        for j in jobs:
            need = {j["start"]} | ({j["end"]} if j["end"] else set())
            if need.issubset(available_imgs):
                filtered.append(j)
            else:
                print(f"Skipping {j['name']} (missing keyframe: {need - available_imgs})", flush=True)
        jobs = filtered
        if want_flute and FLUTE_IMG not in available_imgs:
            print(f"Skipping flute_play (missing keyframe: {FLUTE_IMG})", flush=True)
            want_flute = False

    tx_path = KIMI_DIR / "step03" / "canonical_transform.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8")) if (tx_path.exists() and not args.force) else None

    proc = ensure_comfy_running()
    try:
        t_all = time.time()
        for idx, job in enumerate(jobs, 1):
            name = job["name"]
            mp4 = KIMI_DIR / "video" / f"{name}.mp4"
            s2 = KIMI_DIR / "step02" / f"{name}.webm"
            s3 = KIMI_DIR / "step03" / f"{name}.webm"
            s4 = KIMI_DIR / "step04" / f"{name}.webm"
            pv = KIMI_DIR / "previews" / f"{name}_preview.png"

            print(f"\n[{idx}/{len(jobs)}] === kimi/{name} ===", flush=True)
            if args.force or not mp4.exists():
                wf = build_workflow(
                    name=name,
                    prompt_text=job["prompt"],
                    start_image=job["start"],
                    end_image=job["end"],
                    negative_text=job["neg"],
                    length=job["length"],
                    seed=job["seed"],
                )
                run_comfy_job(wf, mp4, name)
            else:
                print(f"  Using existing {mp4.name}", flush=True)

            if args.force or not s4.exists():
                w, h, _ = chroma_key_mp4(mp4, s2)
                if tx is None:
                    tx = measure_standing_transform(s2, w, h)
                    tx_path.parent.mkdir(parents=True, exist_ok=True)
                    tx_path.write_text(json.dumps(tx, indent=2), encoding="utf-8")
                    print(f"  Locked canonical_transform: scale={tx['scale']}, ox={tx['overlay_x']}, oy={tx['overlay_y']}", flush=True)
                normalize_step03(s2, s3, tx, is_drag_pendulum=job["is_drag"])
                tone_locked_step04(s3, s4, name)
                make_preview_sheet(s4, pv, num_frames=(12 if job["is_drag"] else 8))
                print(f"  Post-processed -> {s4.name} ({s4.stat().st_size / 1e3:.1f} KB)", flush=True)
            else:
                print(f"  Already finished {s4.name}", flush=True)

        if want_flute:
            s4_flute = KIMI_DIR / "step04" / "flute_play.webm"
            pv_flute = KIMI_DIR / "previews" / "flute_play_preview.png"
            print("\n=== kimi/flute_play (2-part stitched 65f + 65f) ===", flush=True)
            if args.force or not s4_flute.exists():
                if tx is None:
                    raise RuntimeError("canonical_transform.json missing — render idle first!")
                flute_parts = [
                    {"name": "flute_in", "start": FRONT_IMG, "end": FLUTE_IMG, "seed": 8321, "prompt": FLUTE_IN_PROMPT},
                    {"name": "flute_out", "start": FLUTE_IMG, "end": FRONT_IMG, "seed": 8322, "prompt": FLUTE_OUT_PROMPT},
                ]
                s3_parts = []
                for pjob in flute_parts:
                    pname = pjob["name"]
                    mp4 = KIMI_DIR / "video" / f"{pname}.mp4"
                    s2 = KIMI_DIR / "step02" / f"{pname}.webm"
                    s3 = KIMI_DIR / "step03" / f"{pname}.webm"
                    if args.force or not mp4.exists():
                        wf = build_workflow(
                            name=pname,
                            prompt_text=pjob["prompt"],
                            start_image=pjob["start"],
                            end_image=pjob["end"],
                            negative_text=DEFAULT_NEG,
                            length=65,
                            seed=pjob["seed"],
                        )
                        run_comfy_job(wf, mp4, pname)
                    chroma_key_mp4(mp4, s2)
                    normalize_step03(s2, s3, tx, is_drag_pendulum=False)
                    s3_parts.append(s3)
                s3_comb = KIMI_DIR / "step03" / "flute_play.webm"
                stitch_step03_pair(s3_parts[0], s3_parts[1], s3_comb)
                tone_locked_step04(s3_comb, s4_flute, "flute_play")
                make_preview_sheet(s4_flute, pv_flute, num_frames=12)
                print(f"  Post-processed stitched -> {s4_flute.name} ({s4_flute.stat().st_size / 1e3:.1f} KB)", flush=True)
            else:
                print(f"  Already finished {s4_flute.name}", flush=True)

        print(f"\nALL REQUESTED KIMI CLIPS DONE in {(time.time() - t_all) / 60:.1f} min!", flush=True)
        return 0
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
