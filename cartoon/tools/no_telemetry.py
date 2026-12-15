"""Disable ONNX Runtime (Microsoft) telemetry. MUST run before importing onnxruntime/rembg.

disable_telemetry_events() does NOT stop OneCollector traffic (verified
2026-12-14); only ORT_DISABLE_TELEMETRY=1 set before the native module
loads works. Both rembg-venv and whisper-venv also carry an
ort_no_telemetry.pth startup hook setting this + HF offline, because a
venv sitecustomize.py is shadowed by /usr/lib/python3.12/sitecustomize.py
and never runs.
"""
import os
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
