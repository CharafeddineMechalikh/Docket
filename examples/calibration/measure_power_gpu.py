#!/usr/bin/env python3
"""Sample GPU board power in a background thread while a workload runs on the same device.

Companion to the NVML capture in measurements/t4-power-nvml-2026-11-18.json. That capture sampled
power from the main thread between synchronous generate calls, which yielded only six active samples
because each call blocks Python for about three seconds. Here a daemon thread samples independently,
so the active phase gets the same cadence as the idle phase.

Run in Kaggle/Colab after pip-installing nvidia-ml-py, transformers and torch. Writes
power-capture-threaded.json next to this file's working directory.
"""
from __future__ import annotations

import json
import statistics as st
import threading
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

try:
    import pynvml
except ImportError:
    import subprocess

    pynvml = None


IDLE_SECONDS = 20
ACTIVE_SECONDS = 30
SAMPLE_EVERY = 0.05
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"


def make_reader():
    if pynvml is not None:
        try:
            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            name = pynvml.nvmlDeviceGetName(handle)
            if isinstance(name, bytes):
                name = name.decode()
            return (lambda: pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0), name, "pynvml"
        except Exception:
            pass
    cmd = ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"]

    def read():
        return float(subprocess.check_output(cmd, text=True).strip().splitlines()[0])

    name = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                                   text=True).strip().splitlines()[0]
    return read, name, "nvidia-smi"


class Sampler(threading.Thread):
    def __init__(self, reader, interval):
        super().__init__(daemon=True)
        self.reader = reader
        self.interval = interval
        self.values = []
        self._stop = threading.Event()

    def run(self):
        while not self._stop.is_set():
            try:
                self.values.append(self.reader())
            except (ValueError, OSError):
                pass
            time.sleep(self.interval)

    def stop(self):
        self._stop.set()
        self.join(timeout=2)


def summarize(v):
    sv = sorted(v)
    return {
        "n": len(v), "mean_w": round(st.mean(v), 3),
        "sd_w": round(st.stdev(v), 3) if len(v) > 1 else 0.0,
        "median_w": round(st.median(v), 3),
        "p95_w": round(sv[int(0.95 * (len(sv) - 1))], 3),
        "min_w": round(sv[0], 3), "max_w": round(sv[-1], 3),
    }


def main():
    reader, device, source = make_reader()
    print(f"device={device} source={source}")

    idle = Sampler(reader, SAMPLE_EVERY)
    idle.start()
    time.sleep(IDLE_SECONDS)
    idle.stop()

    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16).to("cuda").eval()
    ids = torch.randint(0, len(tok), (1, 512), device="cuda", dtype=torch.long)
    with torch.inference_mode():
        model.generate(ids, max_new_tokens=8, do_sample=False, use_cache=True)  # warm-up
    torch.cuda.synchronize()

    active = Sampler(reader, SAMPLE_EVERY)
    active.start()
    with torch.inference_mode():
        model.generate(ids, max_new_tokens=4096, do_sample=False, use_cache=True)
    torch.cuda.synchronize()
    active.stop()

    out = {
        "device": device, "power_source": source,
        "scope": "GPU board power (NVML), not whole-system",
        "model": MODEL, "precision": "fp16",
        "protocol": {"idle_s": IDLE_SECONDS, "active_s": ACTIVE_SECONDS,
                     "sample_every_s": SAMPLE_EVERY, "background_thread": True},
        "idle_watts": summarize(idle.values),
        "active_watts": summarize(active.values),
        "delta_watts": round(st.mean(active.values) - st.mean(idle.values), 3),
    }
    with open("power-capture-threaded.json", "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
