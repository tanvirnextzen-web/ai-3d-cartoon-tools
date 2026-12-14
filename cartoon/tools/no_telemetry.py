"""Disable ONNX Runtime (Microsoft) telemetry before rembg use."""
try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except Exception:
    pass
