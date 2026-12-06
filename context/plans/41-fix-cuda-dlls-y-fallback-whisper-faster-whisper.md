# Plan 41: Fix de DLLs CUDA (`cublas64_12.dll`) y Fallback Resiliente en `faster-whisper`

**Estado:** COMPLETADO (100% tests en verde)  
**Rama:** `release-v3.0`  
**Skills Aplicadas:** `senior-code-craft`  
**Relación con Decisiones (`context/DECISIONS.md`):** Complementa **D-014 / D-015** (soporte CUDA portátil y fallback zero-crash en `faster-whisper`).

---

## 1. Diagnóstico (Evidencia en `data/autoshorts.log`)

Al revisar `data/autoshorts.log` (líneas 120–133) y `python_backend/transcription.py`:

1. **Error real en ejecución:**
   ```text
   [WHISPER] Using faster-whisper CTranslate2 'large-v3-turbo' on cuda (float16)...
   [ERROR] Error en faster-whisper: Library cublas64_12.dll is not found or cannot be loaded
   ```
2. **Causa raíz doble:**
   - **Rutas DLL incompletas en Windows (`transcription.py` L125-135):** `cublas64_12.dll` y `cudnn_ops64_9.dll` sí están en `site-packages/torch/lib/` (y en otros entornos en `nvidia/cublas/bin` o `nvidia/cudnn/bin`), pero `transcribe_local()` solo registra con `os.add_dll_directory()` los directorios `get_resource_dir()` y `sys.executable.parent`. Al no incluir `torch/lib`, `nvidia/*/bin` ni `ctranslate2` de `site-packages` (ni añadirlos a `PATH`), `ctranslate2` no encuentra `cublas64_12.dll` al ejecutar la inferencia en GPU.
   - **Fallback a CPU incompleto (`transcription.py` L141-171):** `WhisperModel(...)` instancia sin lanzar error, pero `cublas64_12.dll` falla **después**, al ejecutar `model.transcribe()` / iterar `segments_gen`. El `try...except` actual solo envuelve la carga de `WhisperModel`, por lo que nunca activa el fallback a `cpu (int8)` si la inferencia falla en CUDA.

---

## 2. Alcance

- `python_backend/transcription.py`:
  - Extraer helper `_register_cuda_dll_directories()` que registre de forma idempotente `get_resource_dir()`, `sys.executable.parent`, `ctranslate2`, `torch/lib`, `nvidia/cublas/bin`, `nvidia/cudnn/bin` y `nvidia/cuda_runtime/bin` en `site-packages` (vía `os.add_dll_directory` y `PATH`).
  - Envolver la inicialización + ejecución de `model.transcribe()` (hasta consumir el generador) en un bucle/fallback limpio: si `device == "cuda"` falla en carga o inferencia, liberar recursos y reintentar automáticamente con `device = "cpu", compute_type = "int8"`.
- `tests/test_v30_regression.py`:
  - Añadir tests unitarios que verifiquen `_register_cuda_dll_directories()` y el fallback automático a CPU `int8` cuando `model.transcribe()` lanza `RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")` en modo CUDA.

---

## 3. Paso a Paso Técnico

1. **TDD:** Añadir tests en `tests/test_v30_regression.py` simulando el fallo de `cublas64_12.dll` dentro de `model.transcribe()` en CUDA y validando el reintento automático en CPU `int8`.
2. **Implementación:** Añadir `_register_cuda_dll_directories()` y unificar la carga + transcripción en `_run_whisper_attempt(device, compute_type)` dentro de `python_backend/transcription.py`.
3. **Verificación:** Correr `python -m unittest discover -s tests -p "test_*.py" -v` al 100% en verde y probar `transcribe_local` con el Python real del sistema.

---

## 4. Riesgos e Implicaciones

- Riesgo mínimo: cambio acotado a `python_backend/transcription.py`. Registrar directorios inexistentes se omite con `is_dir()`, y en modo CPU `int8` el rendimiento es menor que CUDA pero garantiza cero bloqueos si faltaran DLLs de GPU en otro equipo.

---

## 5. Estrategia de Testing

- **Unitario:** Mockear `WhisperModel` lanzando `RuntimeError("Library cublas64_12.dll is not found")` en `transcribe()` cuando `device="cuda"`, verificando segunda llamada con `device="cpu", compute_type="int8"` y retorno válido de segmentos.
- **Suite completa:** `python -m unittest discover -s tests -p "test_*.py" -v` 100% en verde.

---

## 6. 🚦 Recomendación EGM (Semáforo de Complejidad y Tokens)

🟢 **Tarea Pequeña / Acotada (No requiere EGM)**

Bug puntual y reproducido con traza exacta en `data/autoshorts.log`, aislado en `python_backend/transcription.py`.

Responde **`PLAN APROBADO`** para aplicar el fix y los tests directamente.
