import sys
import os
from typing import Any, Callable, Dict, List, Optional
from pathlib import Path
import warnings
from .logger import log_buffer
from .paths import get_resource_dir

warnings.filterwarnings("ignore", message=".*Triton.*")

_DLL_DIR_HANDLES: List[Any] = []


def _register_cuda_dll_directories() -> List[str]:
    """Registra rutas de DLLs CUDA (portable, torch/lib, nvidia/*, ctranslate2) en Windows."""
    if sys.platform != "win32":
        return []

    candidates: List[Path] = []
    try:
        base_dir = get_resource_dir()
        candidates.extend([base_dir, base_dir / "ctranslate2"])
    except Exception:
        pass

    exe_dir = Path(sys.executable).parent
    candidates.extend([exe_dir, exe_dir / "ctranslate2"])

    try:
        import site
        sp_roots: List[str] = []
        if hasattr(site, "getsitepackages"):
            sp_roots.extend(site.getsitepackages() or [])
        if hasattr(site, "getusersitepackages"):
            usp = site.getusersitepackages()
            if usp:
                sp_roots.append(usp)
        for root_str in sp_roots:
            sp = Path(root_str)
            candidates.extend([
                sp / "torch" / "lib",
                sp / "ctranslate2",
                sp / "nvidia" / "cublas" / "bin",
                sp / "nvidia" / "cudnn" / "bin",
                sp / "nvidia" / "cuda_runtime" / "bin",
            ])
    except Exception:
        pass

    registered: List[str] = []
    seen = set()
    current_path = os.environ.get("PATH", "")
    path_parts = [p for p in current_path.split(os.pathsep) if p]

    for cand in candidates:
        try:
            resolved = str(cand.resolve())
        except Exception:
            resolved = str(cand)
        key = resolved.lower()
        if key in seen or not cand.is_dir():
            continue
        seen.add(key)
        try:
            handle = os.add_dll_directory(resolved)
            _DLL_DIR_HANDLES.append(handle)
            registered.append(resolved)
        except Exception:
            pass
        if resolved not in path_parts:
            path_parts.insert(0, resolved)

    if path_parts:
        os.environ["PATH"] = os.pathsep.join(path_parts)
    return registered


WHISPER_SPECS = {
    "tiny": {"vram": "~0.5 GB", "desc": "Ultrarrápido y mínimo consumo de memoria", "recommended": False},
    "base": {"vram": "~0.7 GB", "desc": "Rápido y ligero para pruebas o equipos modestos", "recommended": False},
    "small": {"vram": "~1.2 GB", "desc": "Equilibrado para transcripción ágil en hardware estándar", "recommended": False},
    "medium": {"vram": "~2.5 GB", "desc": "Gran precisión en diálogos y fondos ruidosos", "recommended": False},
    "large-v3-turbo": {"vram": "~3.2 GB", "desc": "Alta precisión y velocidad máxima optimizada (Faster Turbo)", "recommended": True},
    "large-v3": {"vram": "~4.5 GB", "desc": "Máxima precisión absoluta en acentos y jerga gamer", "recommended": False},
}


def faster_whisper_available() -> bool:
    try:
        import faster_whisper
        return True
    except ImportError:
        return False


def get_installed_whisper_models() -> List[Dict[str, Any]]:
    installed_ids = set()

    # Check faster-whisper Hugging Face cache
    hf_hub_dir = os.path.expanduser("~/.cache/huggingface/hub")
    if os.path.exists(hf_hub_dir):
        for d in os.listdir(hf_hub_dir):
            dl = d.lower()
            if "faster-whisper" in dl:
                for mid in ["large-v3-turbo", "large-v3", "medium", "small", "base", "tiny"]:
                    if mid in dl:
                        installed_ids.add(mid)

    models = []
    ordered_ids = ["large-v3-turbo", "large-v3", "medium", "base", "small", "tiny"]
    for mid in ordered_ids:
        spec = WHISPER_SPECS.get(mid, {"vram": "~2 GB", "desc": "Modelo estándar", "recommended": False})
        is_installed = mid in installed_ids or (mid == "large-v3-turbo" and "turbo" in installed_ids)
        models.append({
            "id": mid,
            "name": mid,
            "vram": spec["vram"],
            "desc": spec["desc"],
            "recommended": spec["recommended"],
            "downloaded": is_installed
        })
    return models


def whisper_available() -> bool:
    return faster_whisper_available()


def transcribe_local(
    audio_path: str,
    model_name: str = "large-v3-turbo",
    progress_callback: Optional[Any] = None,
    is_cancelled: Optional[Callable[[], bool]] = None
) -> Dict[str, Any]:
    if is_cancelled and is_cancelled():
        raise InterruptedError("Transcripción cancelada antes de cargar el modelo.")

    if not faster_whisper_available():
        raise RuntimeError("faster-whisper no está instalado. Ejecuta: pip install faster-whisper")

    from faster_whisper import WhisperModel

    has_cuda = False
    try:
        import ctranslate2
        has_cuda = ctranslate2.get_cuda_device_count() > 0
    except Exception:
        try:
            import torch
            has_cuda = torch.cuda.is_available()
        except Exception:
            has_cuda = False

    device = "cuda" if has_cuda else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    gamer_initial_prompt = (
        "clutch, headshot, rushear, lootear, drop, respawn, hitbox, nerfeo, buff, "
        "streamer, lag, ping, push, dault, noob, ace, pentakill, clip, directo, "
        "discord, twitch, youtube, shorts, partida, gameplay, sniper, kill"
    )

    print(f"[WHISPER] Using faster-whisper CTranslate2 '{model_name}' on {device} ({compute_type})...")

    if progress_callback:
        try:
            progress_callback(5)
        except Exception:
            pass

    def _free_resources(m=None, gen=None):
        import gc
        if gen is not None:
            try:
                del gen
            except Exception:
                pass
        if m is not None:
            try:
                del m
            except Exception:
                pass
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass

    # Ensure portable & site-packages CUDA DLL paths (torch/lib, nvidia/*, ctranslate2) are registered in Windows
    _register_cuda_dll_directories()

    def _run_attempt(attempt_device: str, attempt_compute: str) -> Dict[str, Any]:
        model = None
        segments_gen = None
        try:
            model = WhisperModel(model_name, device=attempt_device, compute_type=attempt_compute)

            if is_cancelled and is_cancelled():
                raise InterruptedError("Transcripción cancelada por el usuario.")

            segments_gen, info = model.transcribe(
                audio_path,
                language="es",
                initial_prompt=gamer_initial_prompt,
                word_timestamps=True,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
            )

            total_duration = float(info.duration) if info and info.duration else 1.0
            segments = []
            words = []

            for seg in segments_gen:
                if is_cancelled and is_cancelled():
                    raise InterruptedError("Transcripción cancelada por el usuario.")

                if progress_callback:
                    pct = min(99, max(5, int((float(seg.end) / total_duration) * 100)))
                    try:
                        progress_callback(pct)
                    except Exception:
                        pass

                segments.append({
                    "start": float(seg.start),
                    "end": float(seg.end),
                    "speaker": "S1",
                    "text": str(seg.text).strip()
                })

                if getattr(seg, "words", None):
                    for w in seg.words:
                        words.append({
                            "text": str(w.word).strip(),
                            "start": float(w.start),
                            "end": float(w.end),
                            "speaker": "S1"
                        })

            if progress_callback:
                try:
                    progress_callback(100)
                except Exception:
                    pass

            return {
                "language": getattr(info, "language", "es") or "es",
                "duration": total_duration,
                "speakers": ["S1"],
                "words": words,
                "segments": segments
            }
        finally:
            _free_resources(model, segments_gen)

    try:
        try:
            return _run_attempt(device, compute_type)
        except InterruptedError:
            raise
        except Exception as cuda_err:
            if device == "cuda":
                err_msg = f"[ALERTA] No se pudo ejecutar Whisper en GPU CUDA ({cuda_err}). Cambiando automáticamente a modo CPU (int8)..."
                print(err_msg)
                log_buffer.push(err_msg)
                return _run_attempt("cpu", "int8")
            raise cuda_err

    except InterruptedError:
        print("[CANCELADO] Transcripcion con faster-whisper cancelada y VRAM liberada inmediatamente.")
        raise
    except Exception as e:
        print(f"[ERROR] Error en faster-whisper: {e}")
        raise

