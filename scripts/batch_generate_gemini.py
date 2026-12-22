"""Batch generate all 20 persona-driven ZipZipPipe Gemini Cat Girl (Hakimi) animations on HP Workstation.

Pipeline matches GPT-Dragon v3 / Claude-small / GLM-fox:
- 19 seamless WanFirstLastFrameToVideo clips (832x480, 81f @ 16fps, 4-step LightX2V), including bonus `spinosaurus` mode
- 1 dedicated WanImageToVideo (97f @ 16fps) refined collar-pendulum drag clip (10.0s @ 24fps)
- Canonical standing transform locked from idle (2160x1215, TARGET_HEIGHT=900, FEET_Y=1115) — 1:1 parity with GPT/Claude/GLM!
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
GEM_DIR = ROOT / "gemini"
COMFY_DIR = ROOT / "ComfyUI_windows_portable"
COMFY_PY = COMFY_DIR / "python_embeded" / "python.exe"
COMFY_MAIN = COMFY_DIR / "ComfyUI" / "main.py"
COMFY_IN = COMFY_DIR / "ComfyUI" / "input"
COMFY_OUT = COMFY_DIR / "ComfyUI" / "output"
COMFY_URL = "http://127.0.0.1:8188"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
FFPROBE = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffprobe.exe")

FRONT_IMG = "gemini-front-832x480.png"
SLEEP_IMG = "gemini-sleep-832x480.png"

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
    "JPEG压缩残留，残缺，多余的手指，畸形的手，畸形的脸，毁容，多余的尾巴，尾巴消失变形，眼睛同色，瞳色错位，"
    "背景变色，背景出现杂物或阴影，人物漂移出画幅，人物放大缩小，镜头推拉晃动，切边"
)

DRAG_NEG = (
    "大睁圆眼，呆萌睁大眼睛，惊慌张大嘴，张嘴大叫，O型嘴，夸张表情，颜艺，满脸通红，害羞大哭，"
    "乱踢乱蹬，手舞足蹈，T字形张开双臂，站立不动，落回地面站直，眼睛同色，瞳色错位，"
    "色调艳丽，过曝，静态，细节模糊不清，字幕，水印，文字，风格变化，画质差，低质量，"
    "残缺，多余的手指，畸形的手，畸形的脸，背景变色，背景出现杂物或阴影，出现人手，出现鼠标光标，出现绳子，切边"
)

PREFIX = (
    "固定机位，纯粹均匀的纯绿色绿幕背景（#00FF00），无阴影无渐变无地面线。"
    "画面正中央的Q版星辰蓝紫渐变长卷发猫娘少女（蓝紫渐变粉紫超长卷发、头顶俏皮呆毛、双侧小丸子头、蓝紫粉内耳毛绒猫耳、"
    "左侧大号幻彩金边四芒星发饰、左粉右金异色瞳、古灵精怪猫猫嘴、深靛蓝金边星辰露脐短上衣与胸口白底幻彩四芒星、"
    "轻盈飘逸的深蓝紫金边长款星辰广袖、深蓝金链星辰百褶短裙配白蕾丝衬裙与双星辰飘带、右腿深蓝星辰腿环、"
    "白色堆堆袜与虹彩厚底玛丽珍鞋、身后蓬松蓝紫渐变粉毛绒猫尾）"
    "保持清晰稳定的精致二次元赛璐璐线稿画风，头身比、异色瞳、猫耳猫尾、服装与大小全程固定，"
    "所有动作与幻彩星辰微光全程保持在绿幕中央安全区内，绝不触碰或超出画面边缘，无镜头推拉晃动。"
    "任何星芒光效、背帆虚影与小道具都从无到有自然凝聚出现，并在动作结束前彻底消散，末帧画面干净无残留。"
)

FLF2V_CLIPS = [
    {
        "name": "idle",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7201,
        "prompt": (
            PREFIX + "星辰蓝紫卷发猫娘保持原地灵动正面站立，双脚不动。她轻盈平稳地呼吸，头顶呆毛欢快微颤，"
            "左粉右金异色瞳从容灵动地眨眼两次、微微偏头含着古灵精怪的猫猫浅笑；"
            "毛绒猫耳俏皮轻轻一抖，宽大星辰衣袖与双侧星辰飘带随轻风微晃，"
            "身后蓬松蓝紫粉渐变猫尾在身侧欢快舒展轻摆，首尾无缝回到标准正面站立。"
        ),
    },
    {
        "name": "turn",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7202,
        "prompt": (
            PREFIX + "星辰猫娘轻盈地双手略微提起深蓝白蕾丝星辰裙侧，原地向左侧优雅旋转至侧身与背影展示三面轮廓，"
            "蓝紫渐变粉紫超长卷发、左侧四芒星发饰、双侧长星辰飘带与蓬松猫尾随转身划出流畅柔顺的弧线，"
            "随后轻快从容地转回正面站定，俏皮灵动，首尾无缝衔接。"
        ),
    },
    {
        "name": "walk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7203,
        "prompt": (
            PREFIX + "星辰猫娘略微朝向左前方迈开轻快俏皮的小猫步原地踱步散心，"
            "白色堆堆袜与虹彩厚底玛丽珍鞋有节奏地交替轻踏，宽袖自然轻摆，头顶呆毛与毛绒猫耳随步伐欢快轻颤，"
            "双侧星辰飘带与蓬松蓝紫粉渐变猫尾轻快摇曳，异色瞳含着明媚笑意，最后轻盈站定回到正面站立。"
        ),
    },
    {
        "name": "greet",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7204,
        "prompt": (
            PREFIX + "星辰猫娘活力满满地微微歪头，右手轻盈抬起像可爱小猫爪似的向你俏皮挥手打招呼，"
            "左粉右金异色瞳弯成闪亮愉悦的月牙、露出古灵精怪的猫猫笑，一两颗细小精致的幻彩蓝紫四角星微光在指尖轻盈闪烁随即消散，"
            "猫耳与呆毛欢快颤动、蓬松蓝紫渐变猫尾得意轻摆，最后轻快放下手回到正面站立。"
        ),
    },
    {
        "name": "nano_banana",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7205,
        "prompt": (
            PREFIX + "星辰猫娘眼睛一亮仿佛灵感迸发，右手灵巧抬起在指间自然凝出一支小巧精致的金黄色香蕉造型魔法画笔（干净极简无乱码文字），"
            "左手轻轻扶腰，开心地挥动香蕉画笔在身前空中画出一道柔和梦幻的蓝紫粉星辰流光弧线，"
            "她露出「Nano Banana 启动啦」的得意俏皮猫猫笑，猫耳与蓬松大猫尾欢快轻摇，"
            "随后香蕉画笔与星光弧线化作细碎星尘彻底消散，她自然垂手回到正面站立。"
        ),
    },
    {
        "name": "antigravity",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7206,
        "prompt": (
            PREFIX + "星辰猫娘忽然启动反重力能力，身体轻盈地原地离地缓缓向上悬浮起一小段高度（全程稳稳留在绿幕中央安全区内绝不切边），"
            "超长蓝紫粉渐变卷发、星辰宽袖、双侧星辰长飘带与蓬松猫尾在失重状态中优雅地飘散飞扬，"
            "两三枚细小柔和的幻彩蓝紫四角星微光围绕她轻盈旋转，她舒展双臂开心地微微轻晃脚尖露出惬意又得意的猫猫笑，"
            "随后星光彻底消散，她轻盈优雅地落回地面站稳回到正面站立。"
        ),
    },
    {
        "name": "hiss",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7207,
        "prompt": (
            PREFIX + "星辰猫娘像被逗急了似的瞬间傲娇炸毛！毛绒猫耳警觉地向两侧微微压平、头顶呆毛竖起、蓬松蓝紫猫尾轻轻炸毛蓬起，"
            "双手抬在胸前摆出小小猫爪防卫姿势，左粉右金异色瞳微眯、脸颊微红地露出一点点可爱傲娇的小虎牙轻「哈」了一下（保持精致可爱绝不狰狞崩坏），"
            "随即一秒泄气收起小猫爪、轻咳一声抚平蓬松猫尾装作若无其事，无缝回到正面站立。"
        ),
    },
    {
        "name": "pat_purr",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7208,
        "prompt": (
            PREFIX + "星辰猫娘仿佛被人温柔顺毛摸头一般微微仰起一点小脸，左粉右金异色瞳幸福满足地眯成弯弯的月牙，"
            "脸颊泛起柔和温暖的浅红晕、嘴角弯起惬意的猫猫笑弧，毛绒猫耳舒服地微微轻颤，"
            "身后蓬松蓝紫粉渐变猫尾开心地左右轻快摇摆，随后她心满意足地缓缓睁开异色瞳回到标准正面站立。"
        ),
    },
    {
        "name": "stretch",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7209,
        "prompt": (
            PREFIX + "星辰猫娘像慵懒小猫一样优雅地抬起双臂向上缓缓舒展伸了一个大大的懒腰（双手稳稳留在画幅安全区内绝不触碰顶边），"
            "毛绒猫耳惬意后压、微眯起异色瞳轻叹舒展，超长蓝紫卷发与宽袖顺势轻垂，身后蓬松猫尾高高卷起再轻柔落下，"
            "最后她神清气爽地放下双臂、呆毛一弹回到正面站立。"
        ),
    },
    {
        "name": "sulk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7210,
        "prompt": (
            PREFIX + "星辰猫娘微微偏过小脑袋、双臂优雅轻抱在胸前，白皙脸颊可爱地微微鼓起一点小气，毛绒猫耳不高兴地微微耷拉一点，"
            "左粉右金异色瞳悄悄斜睨过来一眼一副「哼，不理你了喵、快哄我」的娇俏傲娇模样，"
            "蓬松蓝紫猫尾在身后轻轻一甩一甩，随后偷偷弯了弯嘴角松开双臂转回正面站立。"
        ),
    },
    {
        "name": "sleepy_nod",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7211,
        "prompt": (
            PREFIX + "星辰猫娘原地站着渐渐泛起困意，左粉右金异色瞳眼睑微微发沉，毛绒猫耳软软微垂，"
            "右手优雅抬起轻掩唇边克制地打了个可爱小哈欠，小脑袋轻轻向前点了一下差点打瞌睡，"
            "随即猛地一激灵竖起猫耳和呆毛睁大眼睛站直整理一下裙摆装作全程精神饱满，无缝回到标准正面站立。"
        ),
    },
    {
        "name": "work_think",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7212,
        "prompt": (
            PREFIX + "星辰猫娘右手优雅轻托下巴、微微歪头进入认真推演思考，身体左右两侧各轻盈浮现一颗小巧精致的幻彩蓝紫与暖金色四角星微光光点，"
            "左粉右金异色瞳灵动地先向左瞥一眼再向右瞥一眼权衡两套方案，头顶呆毛与猫耳专注微颤，"
            "随后两颗四角星微光柔和消散，她恍然满意地轻点一下头回到正面站立。"
        ),
    },
    {
        "name": "work_code",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7213,
        "prompt": (
            PREFIX + "星辰猫娘双手优雅抬至身前，一缕轻盈闪耀的蓝紫与淡金色星辰微光粒子在指尖前方流转浮现，"
            "她神情专注而充满活力，十指流畅敏捷地在空中星芒粒子间轻点敲击编织代码，蓝紫粉长卷发、双侧星辰飘带与大猫尾随微风轻扬，"
            "随后星光粒子收拢彻底消散，她满意垂手回到正面站立。"
        ),
    },
    {
        "name": "work_review",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7214,
        "prompt": (
            PREFIX + "星辰猫娘双手在身前优雅虚托起一幅柔和半透明的极简蓝紫星辉光幕轮廓（无乱码文字），"
            "左粉右金异色瞳认真细致地从左向右逐行核查上下文细节，随后她双手柔和地向中间一拢将光幕优雅压缩收束成一颗细小星光并彻底消散，"
            "猫耳轻抖一下满意轻点头，从容垂手回到正面站立。"
        ),
    },
    {
        "name": "bonk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7215,
        "prompt": (
            PREFIX + "星辰猫娘像头顶被轻轻敲了一下似的身体微微向后一缩，毛绒猫耳瞬间一抖并轻轻压平、头顶呆毛晃动，"
            "她轻轻蹙起秀眉抬起一只小手轻揉护住头顶呆毛与四芒星发饰，左粉右金异色瞳带着一点委屈又可爱的微嗔望过来，"
            "随即迅速站稳、甩了甩蓬松大猫尾恢复元气满满，无缝回到正面站立。"
        ),
    },
    {
        "name": "spinosaurus",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 7220,
        "prompt": (
            PREFIX + "星辰猫娘仿佛突然被惊吓或触到逆鳞，瞬间激活爆笑又威风的「猫猫开启棘背龙形态」！她猛地微微伏低身子、"
            "灵巧地弓起背部并略微侧身进入炸毛戒备姿态，毛绒猫耳瞬间向两侧压平变成威风可爱的飞机耳，头顶呆毛、超长蓝紫粉卷发与身后大猫尾全部蓬松竖起炸毛！"
            "紧接着她背后沿着弓起的脊背猛然破空展开一道醒目夺目、半透明发光的深蓝紫与幻彩青紫星河棘背龙背帆虚影（清晰高耸的棘背龙鳍刺轮廓与星尘金芒，"
            "全程完整保持在绿幕中央安全区内绝不切边），双手抬起在胸前摆出威慑小猫爪，左粉右金异色瞳锐利微眯、脸颊微红露出可爱小虎牙霸气「哈——」了一声示威（保持精致可爱绝不狰狞崩坏）！"
            "展示片刻后，身后的星河棘背龙背帆化作璀璨细碎星尘彻底消散，她微微一怔随即略带不好意思地抚平耳朵与炸毛大猫尾，轻盈站直无缝回到标准正面站立。"
        ),
    },
    {
        "name": "sleep_in",
        "start": FRONT_IMG,
        "end": SLEEP_IMG,
        "seed": 7216,
        "prompt": (
            PREFIX + "星辰猫娘困意渐浓，温柔地缓缓合上异色瞳，轻柔优雅地屈膝缓缓坐下，"
            "将身后蓬松的蓝紫粉渐变大猫尾顺滑地绕到身前温柔抱进怀里，宽大星辰衣袖、深蓝白蕾丝短裙与蓝紫粉长卷发自然铺展，"
            "毛绒猫耳放松微垂，最终安稳蜷坐、小脸轻贴着毛绒大猫尾进入宁静甜美的熟睡姿势。"
        ),
    },
    {
        "name": "sleep_loop",
        "start": SLEEP_IMG,
        "end": SLEEP_IMG,
        "seed": 7217,
        "prompt": (
            PREFIX + "星辰猫娘保持闭目抱着蓬松蓝紫粉大猫尾蜷坐安睡的姿势，无任何文字无气泡。"
            "她的肩膀、怀中毛绒大猫尾与深蓝白蕾丝裙摆随着平稳深沉的呼吸极轻柔地微微起伏，"
            "毛绒猫耳尖、头顶呆毛与蓝紫粉卷发梢极其轻缓地微动，神态安详甜美，全程保持静止熟睡并无缝回到起始睡姿。"
        ),
    },
    {
        "name": "sleep_out",
        "start": SLEEP_IMG,
        "end": FRONT_IMG,
        "seed": 7218,
        "prompt": (
            PREFIX + "安详抱猫尾坐睡的星辰猫娘猫耳轻颤、长睫微动，缓缓睁开明亮的左粉右金异色瞳轻轻眨了两下清醒过来，"
            "优雅松开怀中蓬松蓝紫粉大猫尾让它轻快摆回身后，轻盈从容地撑起身子站直整理一下深蓝星辰短裙与宽袖，"
            "呆毛欢快一弹，无缝回到灵动可爱的标准正面站立。"
        ),
    },
]

DRAG_PROMPT = (
    "纯正#00FF00绿幕背景，精致二次元日系Q版星辰蓝紫卷发猫娘动画。"
    "画面中央的星辰猫娘少女（蓝紫渐变粉紫超长卷发、头顶呆毛、双丸子头、蓝紫毛绒猫耳、左侧大号幻彩四芒星发饰、"
    "左粉右金异色瞳、深靛蓝金边星辰露脐短上衣与胸口白底四芒星、轻盈飘逸的深蓝紫金边长款星辰广袖、深蓝白蕾丝星辰短裙、右腿星辰腿环、白堆堆袜与虹彩厚底鞋、蓬松渐变猫尾）"
    "被无形力量轻轻拎住后领口悬空提离地面，面对捉弄展现出傲娇又不失优雅的小猫反重力悬空姿态："
    "她的眼型全程保持原画中精致灵动的左粉右金异色瞳（绝对不要睁大圆眼，不要呆萌惊慌），"
    "刚悬空时毛绒猫耳轻轻向后压成委屈又克制的飞机耳，长睫轻颤后半眯着异色瞳向斜上方淡淡斜睨过来一眼，"
    "流露出「反重力猫猫可不需要你拎哦」的一丝傲娇微嗔；樱唇始终优雅轻抿（绝不张大嘴），脸颊仅泛起极淡极克制的一抹薄红。"
    "仪态轻盈优雅：她不乱踢腿也不乱扑腾，双手优雅轻收在胸前（像乖巧收起的小猫爪），双脚厚底鞋并拢、脚尖向下轻垂悬空；"
    "超长蓝紫粉渐变卷发、星辰宽袖、双侧长飘带与蓬松猫尾在空中随微风与轻柔晃动自然飘拂。"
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
    seed: int = 7201,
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
        "inputs": {"video": ["17", 0], "filename_prefix": f"wan_pet/gemini_{name}", "format": "mp4", "codec": "auto"},
    }
    return wf


def run_comfy_job(wf: dict, out_mp4: Path, name: str) -> Path:
    wf_path = GEM_DIR / "workflows" / f"{name}_api.json"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")

    r = requests.post(f"{COMFY_URL}/prompt", json={"prompt": wf}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rejected {name} ({r.status_code}): {r.text}")
    prompt_id = r.json()["prompt_id"]
    print(f"  Queued gemini/{name} (prompt_id={prompt_id})...", flush=True)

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
                cands = sorted((COMFY_OUT / "wan_pet").glob(f"gemini_{name}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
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

    # 10.0s graceful collar-pendulum drag (240 frames @ 24fps)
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
    parser.add_argument("--only", nargs="*", help="Only process specific clip names")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    for fn in (FRONT_IMG, SLEEP_IMG):
        shutil.copy2(GEM_DIR / "assets" / fn, COMFY_IN / fn)

    all_jobs = []
    for c in FLF2V_CLIPS:
        all_jobs.append({**c, "length": 81, "neg": DEFAULT_NEG, "is_drag": False})
    all_jobs.append({
        "name": "drag",
        "start": FRONT_IMG,
        "end": None,
        "seed": 7219,
        "length": 97,
        "prompt": DRAG_PROMPT,
        "neg": DRAG_NEG,
        "is_drag": True,
    })

    jobs = [j for j in all_jobs if j["name"] in set(args.only)] if args.only else all_jobs

    tx_path = GEM_DIR / "step03" / "canonical_transform.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8")) if (tx_path.exists() and not args.force) else None

    proc = ensure_comfy_running()
    try:
        t_all = time.time()
        for idx, job in enumerate(jobs, 1):
            name = job["name"]
            mp4 = GEM_DIR / "video" / f"{name}.mp4"
            s2 = GEM_DIR / "step02" / f"{name}.webm"
            s3 = GEM_DIR / "step03" / f"{name}.webm"
            s4 = GEM_DIR / "step04" / f"{name}.webm"
            pv = GEM_DIR / "previews" / f"{name}_preview.png"

            print(f"\n[{idx}/{len(jobs)}] === gemini/{name} ===", flush=True)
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
                make_preview_sheet(s4, pv, num_frames=(12 if (job["is_drag"] or name == "spinosaurus") else 8))
                print(f"  Post-processed -> {s4.name} ({s4.stat().st_size / 1e3:.1f} KB)", flush=True)
            else:
                print(f"  Already finished {s4.name}", flush=True)

        print(f"\nALL {len(jobs)} GEMINI CLIPS DONE in {(time.time() - t_all) / 60:.1f} min!", flush=True)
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
