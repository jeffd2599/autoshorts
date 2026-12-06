# Plan 42: Empaquetado Portable v3.0.0 (`build_portable.py`) y Subida a `release-v3.0`

**Estado:** COMPLETADO (Build portable generado + push a `release-v3.0`)  
**Rama:** `release-v3.0`  
**Skills Aplicadas:** `senior-code-craft`  
**Relación con Decisiones (`context/DECISIONS.md`):** Sigue **D-010 / D-034 / D-038 / D-040** (distribución `onedir` + PE `Subsystem: 2` GUI + `.zip` portable en `dist/`).

---

## 1. Diagnóstico

Con los últimos ajustes verificados (incluyendo el registro de DLLs CUDA y fallback CPU en `python_backend/transcription.py`), el árbol de trabajo tiene pendientes únicamente:
- `python_backend/transcription.py`
- `tests/test_v30_regression.py`
- `context/plans/41-fix-cuda-dlls-y-fallback-whisper-faster-whisper.md`

`build_portable.py` compila el frontend (`vite build`), construye el ejecutable `onedir` con PyInstaller (`AutoShorts.spec`), fuerza el `Subsystem: 2` (GUI sin consola), crea `portable.mode` y genera `dist/AutoShorts-v3.0.0-windows-x64-portable.zip` (todo dentro de `dist/` y `build/`, ambos ignorados en `.gitignore`).

---

## 2. Alcance

- **Empaquetado local (`dist/`):** Generar `dist/AutoShorts/` y `dist/AutoShorts-v3.0.0-windows-x64-portable.zip` ejecutando `python build_portable.py`.
- **Git (`release-v3.0`):** Hacer commit de los cambios pendientes y subir a `origin/release-v3.0` (`git push origin release-v3.0`).

---

## 3. Paso a Paso Técnico

1. **Verificación previa:** Confirmar `node node_modules/typescript/bin/tsc --noEmit --noUnusedLocals --noUnusedParameters` y `python -m unittest discover -s tests -p "test_*.py" -v` al 100% en verde.
2. **Build Portable:** Ejecutar `python build_portable.py` y verificar la existencia y tamaño de `dist/AutoShorts/AutoShorts.exe` y `dist/AutoShorts-v3.0.0-windows-x64-portable.zip`.
3. **Commit y Push:** Verificar `git status -s` (asegurando que `dist/`, `build/`, `data/` siguen ignorados), hacer `git add -A`, `git commit` y `git push origin release-v3.0`.

---

## 4. Riesgos e Implicaciones

- `AutoShorts.exe` debe estar cerrado antes de ejecutar `build_portable.py` para que pueda limpiar `dist/AutoShorts/` sin bloqueo de archivos en Windows.
- El empaquetado PyInstaller tarda ~1–3 minutos dependiendo de disco/CPU.

---

## 5. Estrategia de Testing

- Validar `tsc --noEmit --noUnusedLocals --noUnusedParameters` (0 errores) y `python -m unittest discover -s tests -p "test_*.py" -v` (100% en verde) antes de empaquetar.
- Verificar que `build_portable.py` termina con código de salida `0` y genera `dist/AutoShorts/AutoShorts.exe` + `.zip` portable.

---

## 6. 🚦 Recomendación EGM (Semáforo de Complejidad y Tokens)

🟢 **Tarea Pequeña / Acotada (No requiere EGM)**

Ejecución estándar de `build_portable.py` y `git push` sobre `release-v3.0`.

Responde **`PLAN APROBADO`** para iniciar el empaquetado y subir los cambios a Git.
