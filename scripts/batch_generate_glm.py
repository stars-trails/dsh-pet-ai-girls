"""Batch generate all 19 persona-driven ZipZipPipe GLM Fox Girl animations on HP Workstation.

Pipeline includes all GPT-Dragon v3 & Claude-small upgrades from frame 1:
- 18 seamless WanFirstLastFrameToVideo clips (832x480, 81f @ 16fps, 4-step LightX2V)
- 1 dedicated WanImageToVideo (97f @ 16fps) cool-sly flattened-ears collar-pendulum drag clip (10.0s @ 24fps)
- Canonical standing transform locked from idle (2160x1215, TARGET_HEIGHT=900, FEET_Y=1115) — exact parity with GPT & Claude!
- Exact monotonic quantile temporal tone-lock (delta ~0 RGB, zero transition flash!)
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
GLM_DIR = ROOT / "glm"
COMFY_DIR = ROOT / "ComfyUI_windows_portable"
COMFY_PY = COMFY_DIR / "python_embeded" / "python.exe"
COMFY_MAIN = COMFY_DIR / "ComfyUI" / "main.py"
COMFY_IN = COMFY_DIR / "ComfyUI" / "input"
COMFY_OUT = COMFY_DIR / "ComfyUI" / "output"
COMFY_URL = "http://127.0.0.1:8188"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
FFPROBE = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffprobe.exe")

FRONT_IMG = "glm-front-832x480.png"
SLEEP_IMG = "glm-sleep-832x480.png"

# Chroma key & normalize constants (identical to GPT-Dragon v3 & Claude-small for 1:1 side-by-side parity)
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
    "色调艳丽，金色，黄色，暖橘色，过曝，静态，细节模糊不清，字幕，水印，乱码文字，风格变化，画质差，低质量，"
    "JPEG压缩残留，残缺，多余的手指，畸形的手，畸形的脸，毁容，多余的尾巴，尾巴消失变形，竖立猫耳，圆老鼠耳，"
    "背景变色，背景出现杂物或阴影，人物漂移出画幅，人物放大缩小，镜头推拉晃动，切边"
)

DRAG_NEG = (
    "大睁圆眼，呆萌睁大眼睛，惊慌张大嘴，张嘴大叫，O型嘴，夸张表情，颜艺，满脸通红，害羞大哭，"
    "乱踢乱蹬，手舞足蹈，T字形张开双臂，站立不动，落回地面站直，竖立猫耳，圆老鼠耳，"
    "金色，黄色，色调艳丽，过曝，静态，细节模糊不清，字幕，水印，文字，风格变化，画质差，低质量，"
    "残缺，多余的手指，畸形的手，畸形的脸，背景变色，背景出现杂物或阴影，出现人手，出现鼠标光标，出现绳子，切边"
)

PREFIX = (
    "固定机位，纯粹均匀的纯绿色绿幕背景（#00FF00），无阴影无渐变无地面线。"
    "画面正中央的Q版黑白墨蓝冷色调平耳狐狸少女（修长水平外展的黑色白绒阔耳狐平耳、黑长直微蓝尾长发、清冷蓝灰眼眸、"
    "头顶白蕾丝花边黑色闭眼图案眼罩、左鬓黑底方块Z徽章与银铃流苏发饰、黑白哥特洛丽塔泡泡袖连衣裙配黑领结与像素十字白裙摆、"
    "黑白系带短靴、身后超大超蓬松白尖黑狐尾）"
    "保持清晰稳定的精致二次元赛璐璐线稿画风，头身比、平耳轮廓、大狐尾、服装与大小全程固定，"
    "所有动作与冰蓝银白极简光效全程保持在绿幕中央安全区内，绝不触碰或超出画面边缘，无镜头推拉晃动。"
    "任何光效与小卡片都从无到有自然凝聚出现，并在动作结束前彻底消散，末帧画面干净无残留。"
)

FLF2V_CLIPS = [
    {
        "name": "idle",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6101,
        "prompt": (
            PREFIX + "清冷平耳狐狸少女保持原地优雅正面站立，双脚不动。她平稳轻柔地呼吸，黑白哥特裙摆微微起伏，"
            "清冷蓝灰眼眸从容眨眼两次；修长水平平耳灵动微颤一下，左鬓银铃随风极轻微摆动，"
            "身后超大蓬松白尖黑狐尾在身侧如云朵般悠然舒展轻摆，神态清冷优雅又带着一丝从容淡定，首尾无缝回到标准正面站立。"
        ),
    },
    {
        "name": "turn",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6102,
        "prompt": (
            PREFIX + "平耳狐狸少女双手优雅轻提黑白哥特裙侧，原地轻盈地向左侧旋转至侧身与背影展示三面轮廓，"
            "修长水平黑狐耳、黑长直发、左鬓银铃丝带与超大蓬松白尖狐尾随优雅转身划出柔顺灵动的弧线，"
            "随后从容转回正面轻轻站定，清冷大方，首尾无缝衔接。"
        ),
    },
    {
        "name": "walk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6103,
        "prompt": (
            PREFIX + "平耳狐狸少女略微朝向左前方迈开轻盈优雅的小碎步原地踱步散心，"
            "黑白系带短靴有节奏地交替轻踏，双手自然轻摆，修长水平平耳随步伐轻柔微颤，"
            "左鬓银铃流苏与身后超大蓬松白尖狐尾欢快轻摇，冷调蓝灰眼眸含着一丝若有若无的淡然笑意，最后轻盈站定回到正面站立。"
        ),
    },
    {
        "name": "greet",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6104,
        "prompt": (
            PREFIX + "平耳狐狸少女左手优雅轻提黑白裙角向你微微屈膝行一个端庄的哥特礼，随即轻盈直起身来，"
            "右手优雅抬起向你轻柔挥手致意，清冷蓝灰眼眸瞬间弯出一道灵动又略带狡黠的狐狸笑弧，嘴角扬起一抹迷人的小坏笑，"
            "水平平耳俏皮一抖、左鬓银铃轻晃、大白尖狐尾得意一摆，最后收手回到清冷端庄的正面站立。"
        ),
    },
    {
        "name": "masked",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6105,
        "prompt": (
            PREFIX + "平耳狐狸少女突然露出狡黠又神秘的小表情，左手灵巧轻抬将头顶那只带白蕾丝花边和闭眼图案的黑色眼罩微微向下拉遮住眼眸，"
            "同时右手优雅地将食指竖在唇前轻轻比出一个「嘘」的神秘手势，微微歪头嘴角噙着狡黠得意的狐狸浅笑仿佛在扮演神秘匿名新模型，"
            "身后超大蓬松白尖狐尾俏皮地左右轻甩，随后她从容地将蕾丝眼罩轻推回头顶原位，恢复清冷淡定的正面站立。"
        ),
    },
    {
        "name": "pricetag",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6106,
        "prompt": (
            PREFIX + "平耳狐狸少女眼眸微微斜睨露出一丝心机又可爱的狡黠浅笑，右手优雅抬起在身侧凭空凝出一枚小巧精致的黑白银边冰蓝几何小标签牌（无乱码文字），"
            "轻轻向上一举展示并微微挑起一侧水平平耳，左手轻抵下巴一副「只是小小调整一下哦」的狡黠得意神情，"
            "大白尖狐尾在身后轻快晃动，随后小标签牌化作几缕冰蓝银白细微星光彻底消散，她自然垂手恢复清冷无辜的正面站立。"
        ),
    },
    {
        "name": "soldout",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6107,
        "prompt": (
            PREFIX + "平耳狐狸少女微微偏过小脑袋，双手向两侧优雅摊开轻轻耸了耸肩，修长水平平耳无奈又带着一丝狡黠得意地轻轻一耷拉，"
            "清冷蓝灰眼眸眨了一下露出「哎呀，又卖光限流了呢，真没办法」的俏皮从容神情，左鬓银铃轻晃，"
            "超大蓬松白尖狐尾在身后悠闲轻扫，最后她淡定放下双手恢复端庄清冷的正面站立。"
        ),
    },
    {
        "name": "sneak_peek",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6108,
        "prompt": (
            PREFIX + "平耳狐狸少女略微压低一点身姿，修长水平平耳警觉地轻轻抖动，先悄悄向左侧斜眸偷瞄探看，"
            "再狡黠地向右侧灵动一瞥东张西望打探动静，指尖优雅轻点唇角露出一丝胸有成竹的狡黠狐狸微扬笑意，"
            "超大白尖狐尾贴着裙侧悄悄摇晃，随后立刻挺直身姿收起表情，装作若无其事回到清冷正面站立。"
        ),
    },
    {
        "name": "play_innocent",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6109,
        "prompt": (
            PREFIX + "平耳狐狸少女轻轻歪过小脑袋，双手乖巧优雅地轻拢在黑白裙摆前，清澈蓝灰眼眸无辜而缓慢地眨了两下，"
            "修长水平平耳软软地轻微颤动，表面看起来乖巧清冷、嘴角却藏着一抹极淡极狡黠的狐狸小笑弧，"
            "超大蓬松白尖狐尾在身后慢悠悠摆动，随后她端正站好回到标准正面站立。"
        ),
    },
    {
        "name": "tail_hug",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6110,
        "prompt": (
            PREFIX + "平耳狐狸少女优雅地转身微侧，将身后超大蓬松的白尖黑狐尾柔顺地绕到身前，双手温柔地抱住毛绒绒的雪白大尾尖，"
            "清冷白皙的小脸轻轻贴近柔软的大尾巴蹭了蹭，蓝灰眼眸满足地微眯成弯弯的月牙、修长水平平耳舒展放松，"
            "随后她优雅松开手让大狐尾顺滑摆回身后，从容整理裙摆回到清冷正面站立。"
        ),
    },
    {
        "name": "sleepy_nod",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6111,
        "prompt": (
            PREFIX + "平耳狐狸少女原地静立渐渐泛起困意，冷调蓝灰眼睑微微发沉，修长水平平耳软软微微向下垂了一点，"
            "右手优雅抬起轻掩唇边克制地打了个小哈欠，小脑袋轻轻向前点了一下差点打瞌睡，"
            "随即瞬间一激灵清醒过来、平耳迅速绷回水平并优雅站直理平裙摆装作全程清醒，无缝回到标准正面站立。"
        ),
    },
    {
        "name": "work_think",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6112,
        "prompt": (
            PREFIX + "平耳狐狸少女右手优雅轻托下巴、左手轻扶裙腰微微歪头进入冷静深沉的推理思索，清冷蓝灰眼眸微眯向上凝视推演线索，"
            "两三枚细小精致的冰蓝与银白色极简像素微光光点在她头侧缓缓旋转随后彻底消散，"
            "修长水平平耳专注微颤、大白尖狐尾缓慢轻摆，最后冷静地轻轻点头示意已有答案，回到清冷正面站立。"
        ),
    },
    {
        "name": "work_code",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6113,
        "prompt": (
            PREFIX + "平耳狐狸少女双手优雅抬至身前，一缕柔和清爽的冰蓝色与银白色极简像素光点（呼应她裙摆的像素十字纹）在指尖前方轻盈浮现，"
            "她神情清冷专注、十指流畅敏捷地在空中光点间轻点敲击编织，黑长直发尾、左鬓银铃与超大蓬松白尖狐尾随微风轻盈拂动，"
            "随后像素光点收拢彻底消散，她从容垂手回到标准正面站立。"
        ),
    },
    {
        "name": "work_review",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6114,
        "prompt": (
            PREFIX + "平耳狐狸少女双手在胸前优雅虚托起一幅柔和半透明的极简银白冰蓝微光面板轮廓（无乱码文字），"
            "清冷蓝灰眼眸冷静锐利地从左向右逐行审阅核对，中段微蹙秀眉停顿复核一处细节，"
            "随即舒展眉梢满意地轻点一下头、指尖轻划确认无误，冰蓝微光面板随之彻底消散，她淡定垂手回到正面站立。"
        ),
    },
    {
        "name": "bonk",
        "start": FRONT_IMG,
        "end": FRONT_IMG,
        "seed": 6115,
        "prompt": (
            PREFIX + "平耳狐狸少女像头顶被轻轻敲了一下似的身体微微向后一缩，修长水平平耳瞬间警觉一抖并微微向下压平，"
            "左鬓银铃叮铃甩动，她轻轻蹙起秀眉抬起一只小手护住头顶蕾丝眼罩，清冷蓝灰眼眸带着一丝克制又可爱的小嗔怒斜瞥过来，"
            "随即迅速站稳、理平黑长直发与平耳恢复高冷体面，无缝回到正面站立。"
        ),
    },
    {
        "name": "sleep_in",
        "start": FRONT_IMG,
        "end": SLEEP_IMG,
        "seed": 6116,
        "prompt": (
            PREFIX + "平耳狐狸少女困意渐浓，双手轻柔优雅地抬起将头顶那只带白蕾丝花边和双闭眼睫毛图案的黑色眼罩缓缓向下拉戴在眼睛上，"
            "随后柔和屈膝缓缓坐下，将超大超蓬松的白尖黑狐尾顺滑地绕到身前紧紧抱在怀里，黑白哥特大裙摆与黑长直发自然铺展，"
            "修长水平平耳放松微垂，最终安稳蜷坐、戴着闭眼蕾丝眼罩怀抱大白尖狐尾进入宁静熟睡姿势。"
        ),
    },
    {
        "name": "sleep_loop",
        "start": SLEEP_IMG,
        "end": SLEEP_IMG,
        "seed": 6117,
        "prompt": (
            PREFIX + "平耳狐狸少女保持戴着黑色白蕾丝闭眼图案眼罩、怀抱超大蓬松白尖狐尾蜷坐熟睡的姿势，无任何文字无气泡。"
            "她的肩膀、怀中毛绒绒的大狐尾与黑白哥特裙摆随着平稳深沉的呼吸极轻柔地微微起伏，"
            "修长水平狐耳尖、黑长直发梢与左鬓银铃极轻缓地微动，神态清冷安详，全程保持静止熟睡并无缝回到起始睡姿。"
        ),
    },
    {
        "name": "sleep_out",
        "start": SLEEP_IMG,
        "end": FRONT_IMG,
        "seed": 6118,
        "prompt": (
            PREFIX + "戴着黑色蕾丝闭眼眼罩抱大狐尾安睡的平耳狐狸少女耳尖轻颤，双手轻柔抬起将黑色蕾丝眼罩优雅地向上推回头顶原位，"
            "缓缓睁开清澈冷调的蓝灰眼眸轻轻眨了两下清醒过来，随即松开怀中超大白尖狐尾让它自然摆回身后，"
            "轻盈从容地撑起身子站直整理一下黑白裙摆，无缝回到清冷优雅的标准正面站立。"
        ),
    },
]

DRAG_PROMPT = (
    "纯正#00FF00绿幕背景，精致二次元日系Q版黑白墨蓝平耳狐狸少女动画。"
    "画面中央的Q版平耳狐狸少女（修长水平黑狐平耳、黑长直发、清冷蓝灰眼眸、头顶白蕾丝黑色闭眼眼罩、左鬓Z徽章银铃流苏、"
    "黑白哥特洛丽塔连衣裙、黑白系带短靴、超大蓬松白尖黑狐尾）"
    "被无形力量轻轻拎住后领口悬空提离地面，面对捉弄依然保持着清冷又带一丝狡黠的高贵小狐狸仪态："
    "她的眼型全程保持原画中清冷克制的蓝灰眼眸（绝对不要睁大圆眼，不要呆萌惊慌），"
    "刚悬空时修长水平平耳轻轻向后压平变成有点嫌弃又克制的飞机耳，长睫轻颤后半眯着蓝灰眼眸向斜上方淡淡斜睨过来一眼，"
    "神态清冷淡定中透出一丝「拎狐狸可是要加价的哦」的狡黠微嗔；樱唇始终优雅轻抿（绝不张大嘴），脸颊仅泛起极淡极克制的一抹薄红。"
    "仪态从容优雅：她不乱踢腿也不乱扑腾，双手端庄轻护在胸前黑领结处，双脚黑白短靴优雅并拢、脚尖向下轻垂悬空；"
    "黑长直发、左鬓银铃流苏、黑白哥特大裙摆与超大蓬松白尖狐尾在空中随轻柔晃动自然垂荡飘拂。"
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
    seed: int = 6101,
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
        "inputs": {"video": ["17", 0], "filename_prefix": f"wan_pet/glm_{name}", "format": "mp4", "codec": "auto"},
    }
    return wf


def run_comfy_job(wf: dict, out_mp4: Path, name: str) -> Path:
    wf_path = GLM_DIR / "workflows" / f"{name}_api.json"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")

    r = requests.post(f"{COMFY_URL}/prompt", json={"prompt": wf}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rejected {name} ({r.status_code}): {r.text}")
    prompt_id = r.json()["prompt_id"]
    print(f"  Queued glm/{name} (prompt_id={prompt_id})...", flush=True)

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
                cands = sorted((COMFY_OUT / "wan_pet").glob(f"glm_{name}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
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
    """Downscale step03 -> 640x360 with exact monotonic quantile LUT anchored to Frame 0 (eliminates transition flash)."""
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
        shutil.copy2(GLM_DIR / "assets" / fn, COMFY_IN / fn)

    all_jobs = []
    for c in FLF2V_CLIPS:
        all_jobs.append({**c, "length": 81, "neg": DEFAULT_NEG, "is_drag": False})
    all_jobs.append({
        "name": "drag",
        "start": FRONT_IMG,
        "end": None,
        "seed": 6119,
        "length": 97,
        "prompt": DRAG_PROMPT,
        "neg": DRAG_NEG,
        "is_drag": True,
    })

    if args.only:
        only_set = set(args.only)
        jobs = [j for j in all_jobs if j["name"] in only_set]
    else:
        jobs = all_jobs

    tx_path = GLM_DIR / "step03" / "canonical_transform.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8")) if tx_path.exists() else None

    proc = ensure_comfy_running()
    try:
        t_all = time.time()
        for idx, job in enumerate(jobs, 1):
            name = job["name"]
            mp4 = GLM_DIR / "video" / f"{name}.mp4"
            s2 = GLM_DIR / "step02" / f"{name}.webm"
            s3 = GLM_DIR / "step03" / f"{name}.webm"
            s4 = GLM_DIR / "step04" / f"{name}.webm"
            pv = GLM_DIR / "previews" / f"{name}_preview.png"

            print(f"\n[{idx}/{len(jobs)}] === glm/{name} ===", flush=True)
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

        print(f"\nALL {len(jobs)} GLM CLIPS DONE in {(time.time() - t_all) / 60:.1f} min!", flush=True)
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
