# Plan 44: Restaurar Créditos de Fork (`JayWebtech/autoshorts`) en `README.md`

**Estado:** COMPLETADO (Créditos restaurados + push en `main` y `release-v3.0`)  
**Ramas:** `main` y `release-v3.0`  

---

## 1. Diagnóstico

Al revisar el historial (`release-v1.0:README.md` vs `5618215:README.md`), la sección `## Créditos y Licencia` de `README.md` perdió la atribución al repositorio original `https://github.com/JayWebtech/autoshorts` del cual este proyecto es un *fork* con backend migrado íntegramente a Python 3 / PyWebView.

---

## 2. Alcance

- `README.md` (`## Créditos y Licencia`): restaurar explícitamente el crédito y enlace a `[JayWebtech/autoshorts](https://github.com/JayWebtech/autoshorts)` mencionando que es un fork con backend migrado a Python 3.
- `tests/`: confirmar `python -m unittest discover -s tests -p "test_*.py" -v` en verde.
- Git: commit y push en `main` y sincronización en `release-v3.0`.

---

## 3. 🚦 Recomendación EGM

🟢 **Tarea Pequeña / Acotada (No requiere EGM)**

Responde **`PLAN APROBADO`** para restaurar los créditos en `README.md` y subir el cambio a `main` y `release-v3.0`.
