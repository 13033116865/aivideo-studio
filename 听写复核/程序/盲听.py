"""独立子进程。管道只接收有长度前缀的 16 kHz 单声道 float32 PCM。"""
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import struct
import sys
import time

快照 = Path("/Users/本机用户/.cache/huggingface/hub/models--mlx-community--whisper-small-mlx/snapshots/45f3915923c7a79a5a5b5a7d909d39aeb0e5630e")
预期 = {"weights.npz":"55b6674c9b339702d486e2b1573839a66f8ec8f821ed2886993ef717a86b09f5",
      "config.json":"e8f58e638208af66d5d5d67801259dc7a12d199e971967a9f9d33a8e3635668e"}
参数 = dict(language="zh", task="transcribe", temperature=0.0, initial_prompt=None,
          condition_on_previous_text=False, word_timestamps=True, verbose=None, fp16=True)


def 防下载(*args, **kwargs):
    raise RuntimeError("禁止网络或下载")


def 发送(x):
    print(json.dumps(x, ensure_ascii=False, allow_nan=False), flush=True)


def 主程序():
    if not (os.environ.get("离线分区") in ("实测记录","隔离演练") and os.getenv("HF_HUB_OFFLINE") == "1"
            and sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv) == 1):
        raise RuntimeError("请用隔离启动器")
    for n, h in 预期.items():
        p = (快照/n).resolve(strict=True)
        if p.parent != 快照.parents[1]/"blobs":
            raise ValueError("模型链接超出快照")
        with p.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest() != h:
                raise ValueError("模型校验失败")
    if any(os.path.lexists(快照/n) for n in ("model.safetensors","weights.safetensors")):
        raise ValueError("拒绝加载其他权重")
    def 审计(event, args):
        if event in ("socket.connect","socket.getaddrinfo","socket.sendto","socket.bind","subprocess.Popen"):
            防下载()
    sys.addaudithook(审计)
    import numpy as np
    import mlx.core as mx
    import mlx_whisper
    mlx_whisper.load_models.snapshot_download = 防下载
    mx.set_cache_limit(128*1024**2)
    发送({"快照":str(快照), "文件":预期,"参数":参数,"硬件":str(mx.default_device()),
        "解释器":sys.executable, "版本":{n:md.version(n) for n in
        ("mlx-whisper","mlx","mlx-metal","numpy","numba","llvmlite","scipy","tiktoken","torch","more-itertools")},
        "单路":True,"仅音频输入":True,"允许下载":False})
    for _ in range(30):
        开头 = sys.stdin.buffer.read(4)
        if not 开头:
            return
        长 = struct.unpack(">I", 开头)[0]
        if not 32000 <= 长 <= 90*64000 or 长%4:
            raise ValueError("PCM 长度异常")
        raw = sys.stdin.buffer.read(长)
        audio = np.frombuffer(raw,dtype="<f4").copy()
        if len(raw)!=长 or not np.isfinite(audio).all():
            raise ValueError("PCM 损坏")
        t = time.monotonic()
        结果 = mlx_whisper.transcribe(audio, path_or_hf_repo=str(快照), **参数)
        发送({"音频摘要":hashlib.sha256(raw).hexdigest(),"样本数":len(audio),"推理秒":round(time.monotonic()-t,4),
            "峰值内存字节":mx.get_peak_memory(),"原转写":结果})
        mx.clear_cache()


if __name__ == "__main__":
    主程序()
