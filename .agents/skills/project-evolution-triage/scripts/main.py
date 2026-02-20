#!/usr/bin/env python3
import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Tuple


ALLOWED_MODES = {"generic", "coolify", "k8s", "production"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analiza estado del proyecto y recomienda A/B/C (skill/herramienta/nada)."
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Ruta raíz del proyecto (relativa o absoluta).",
    )
    parser.add_argument(
        "--source",
        action="append",
        default=[],
        help="Archivo de contexto relativo a --root. Repetible.",
    )
    parser.add_argument(
        "--mode",
        default="generic",
        choices=sorted(ALLOWED_MODES),
        help="Perfil de entorno: generic, coolify, k8s o production.",
    )
    parser.add_argument(
        "--recent-days",
        type=int,
        default=30,
        help="Ventana de tiempo para resumir actividad reciente por timestamps.",
    )
    return parser.parse_args()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise ValueError(f"No se pudo leer '{path}': {exc}") from exc


def gather_recent_files(root: Path, recent_days: int) -> List[str]:
    cutoff = datetime.now() - timedelta(days=recent_days)
    recent = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {".git", ".venv", "__pycache__"} for part in p.parts):
            continue
        mtime = datetime.fromtimestamp(p.stat().st_mtime)
        if mtime >= cutoff:
            recent.append(str(p.relative_to(root)).replace("\\", "/"))
    recent.sort()
    return recent


def find_patterns(text: str) -> Dict[str, List[str]]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    recommended = [ln for ln in lines if "RECOMENDADA" in ln.upper()]
    warnings = []
    if re.search(r"\bHTTP\b.*sin autenticaci", text, flags=re.IGNORECASE):
        warnings.append("Comunicacion sin autenticacion detectada.")
    if re.search(r"\blogs\b.*manual", text, flags=re.IGNORECASE):
        warnings.append("Monitoreo manual detectado; riesgo operativo en alta concurrencia.")
    if re.search(r"\bno se\b|\bno tengo\b|\bno se como\b", text, flags=re.IGNORECASE):
        warnings.append("Hay incertidumbre funcional que requiere estandarizacion.")

    decisions = []
    for ln in recommended:
        normalized = re.sub(r"\s+", " ", ln)
        decisions.append(normalized[:220])
    decisions = decisions[:12]

    constraints = []
    for token in [
        "miles de pdf",
        "ghostscript",
        "firma electrónica",
        "trazabilidad",
        "paralelo",
        "reintentos",
        "versionado",
    ]:
        if token.lower() in text.lower():
            constraints.append(token)

    return {
        "decisions_repeated": decisions,
        "warnings": warnings,
        "constraints": sorted(set(constraints)),
    }


def choose_decision(patterns: Dict[str, List[str]], recent_files: List[str]) -> Tuple[str, str]:
    repeated = len(patterns["decisions_repeated"])
    has_operational_warning = len(patterns["warnings"]) > 0
    has_constraints = len(patterns["constraints"]) >= 3
    project_signal = len(recent_files) >= 1

    if repeated >= 5 and has_constraints and project_signal:
        return (
            "B",
            "Existe una tarea operativa repetitiva y validaciones frecuentes que conviene automatizar de forma deterministica.",
        )
    if repeated >= 3 and project_signal:
        return (
            "A",
            "Hay conocimiento reusable por meses activable por intencion humana; conviene encapsularlo como skill.",
        )
    if has_operational_warning and project_signal:
        return (
            "A",
            "Hay reglas y riesgos recurrentes sin estandarizacion; una skill permanente reduce omisiones.",
        )
    return (
        "C",
        "No hay evidencia suficiente de patron estable para fijar una estandarizacion permanente.",
    )


def mode_scope(mode: str) -> Dict[str, Any]:
    base = {
        "mode": mode,
        "profiles_supported": ["generic", "coolify", "k8s", "production"],
        "hardcoded_infra": False,
    }
    if mode == "coolify":
        base["focus"] = ["reverse proxy", "rutas", "deploy app stack", "env vars"]
    elif mode == "k8s":
        base["focus"] = ["namespaces", "ingress", "jobs/workers", "autoscaling"]
    elif mode == "production":
        base["focus"] = ["seguridad", "trazabilidad", "observabilidad", "resiliencia"]
    else:
        base["focus"] = ["agnostico", "portabilidad", "validacion base"]
    return base


def build_phase0(
    root: Path, sources: List[Path], recent_files: List[str], patterns: Dict[str, List[str]]
) -> Dict[str, Any]:
    bullets = []
    if sources:
        bullets.append(f"Se detectaron {len(sources)} archivo(s) de contexto explícito.")
    bullets.append(f"Se detectaron {len(recent_files)} archivo(s) modificados en ventana reciente.")
    if recent_files:
        sample = ", ".join(recent_files[:5])
        bullets.append(f"Archivos recientes ejemplo: {sample}.")
    if patterns["decisions_repeated"]:
        bullets.append("Hay decisiones recomendadas repetidas orientadas a arquitectura cliente-servidor.")
    if "ghostscript" in patterns["constraints"]:
        bullets.append("Se exige optimización de PDFs con Ghostscript bajo condiciones específicas.")
    if "firma electrónica" in patterns["constraints"]:
        bullets.append("No se deben alterar PDFs firmados electrónicamente.")
    if "trazabilidad" in patterns["constraints"]:
        bullets.append("Se requiere trazabilidad por equipo/IP y estado de procesamiento.")
    if "paralelo" in patterns["constraints"]:
        bullets.append("El sistema debe procesar en paralelo con control de carga.")
    if len(bullets) > 10:
        bullets = bullets[:10]

    implicit_rules = [
        "Centralizar lógica de negocio en servidor para mantener consistencia.",
        "Optimizar solo cuando tamaño supere umbral y no exista firma electrónica.",
        "Mantener estado por archivo para reintentos y auditoría.",
    ]
    repeated_patterns = [
        "Validación previa -> decisión -> procesamiento -> registro",
        "Uso de cola de trabajos para concurrencia controlada",
        "Comparación por hash para deduplicación y reenvíos incrementales",
    ]
    critical_warnings = patterns["warnings"] or ["Sin advertencias críticas textuales explícitas en fuentes."]
    long_term_memory = [
        "Regla legal: nunca optimizar PDFs firmados electrónicamente.",
        "Política de reenvío: confirmar reemplazos y procesar solo nuevos/modificados.",
        "Regla operativa: registrar IP real de conexión y hostname cliente por archivo.",
    ]

    return {
        "recent_summary": bullets,
        "decisions_repeated": patterns["decisions_repeated"][:10],
        "implicit_rules": implicit_rules,
        "important_constraints": patterns["constraints"],
        "repeated_patterns": repeated_patterns,
        "critical_warnings": critical_warnings,
        "long_term_knowledge": long_term_memory,
    }


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
    if not root.exists() or not root.is_dir():
        print(f"ERROR: --root no es un directorio válido: {args.root}", file=sys.stderr)
        return 1
    if args.recent_days <= 0:
        print("ERROR: --recent-days debe ser mayor a 0.", file=sys.stderr)
        return 1

    sources = []  # type: List[Path]
    merged_texts = []  # type: List[str]
    for src in args.source:
        src_path = (root / src).resolve()
        if not src_path.exists() or not src_path.is_file():
            print(f"ERROR: Fuente no encontrada o inválida: {src}", file=sys.stderr)
            return 1
        if root not in src_path.parents and src_path != root:
            print(f"ERROR: Fuente fuera de la raíz del proyecto: {src}", file=sys.stderr)
            return 1
        sources.append(src_path)
        merged_texts.append(read_text(src_path))

    if not merged_texts:
        fallback = []
        for candidate in ["inst.md", "README.md", "AGENTS.md"]:
            p = root / candidate
            if p.exists() and p.is_file():
                fallback.append(p)
        if not fallback:
            print(
                "ERROR: No hay fuentes. Usa --source <archivo> o agrega inst.md/README.md/AGENTS.md.",
                file=sys.stderr,
            )
            return 1
        for p in fallback:
            sources.append(p.resolve())
            merged_texts.append(read_text(p))

    corpus = "\n\n".join(merged_texts)
    patterns = find_patterns(corpus)
    recent_files = gather_recent_files(root, args.recent_days)
    decision, reason = choose_decision(patterns, recent_files)

    result = {
        "phase0": build_phase0(root, sources, recent_files, patterns),
        "decision": {
            "selected_option": decision,
            "reason": reason,
        },
        "scope": mode_scope(args.mode),
        "warnings": patterns["warnings"],
        "next_actions": [
            "Aplicar la opción seleccionada (A/B/C) con comandos relativos a la raíz.",
            "Mantener reglas dependientes de infraestructura detrás de --mode.",
            "Validar ejecución determinística con evidencia de salida.",
        ],
        "evidence": {
            "root": str(root),
            "sources": [str(p.relative_to(root)).replace("\\", "/") for p in sources],
            "recent_days": args.recent_days,
            "recent_files_count": len(recent_files),
        },
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
