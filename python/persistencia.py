import os
from pathlib import Path

from modelos import Alumno, MAX_NOTAS, Profesor, crear_programa

BASE_DIR = Path(__file__).resolve().parent
CODIFICACION = "utf-8"


class PersistenciaArchivos:
    """Centraliza todo el acceso a disco: alumnos.txt, profesores.txt y reporte."""

    def __init__(self, directorio: Path = BASE_DIR) -> None:
        self.ruta_alumnos = directorio / "alumnos.txt"
        self.ruta_profesores = directorio / "profesores.txt"
        self.ruta_certificados = directorio / "certificados_pendientes.txt"
        self._asegurar_archivos()

    def _asegurar_archivos(self) -> None:
        for ruta in (self.ruta_alumnos, self.ruta_profesores):
            ruta.parent.mkdir(parents=True, exist_ok=True)
            if not ruta.exists():
                ruta.write_text("", encoding=CODIFICACION)

    @staticmethod
    def _escribir_atomico(ruta: Path, contenido: str) -> None:
        """Escribe en un temporal y reemplaza el archivo final para evitar corrupción."""
        temporal = ruta.with_suffix(f"{ruta.suffix}.tmp")
        with temporal.open("w", encoding=CODIFICACION, newline="\n") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)

    def cargar_alumnos(self) -> tuple[list[Alumno], list[str]]:
        self._asegurar_archivos()
        alumnos: list[Alumno] = []
        avisos: list[str] = []
        esperadas = 4 + MAX_NOTAS

        with self.ruta_alumnos.open("r", encoding=CODIFICACION) as archivo:
            for num, linea in enumerate(archivo, start=1):
                linea = linea.strip()
                if not linea:
                    continue
                partes = [campo.strip() for campo in linea.split(",")]
                if len(partes) != esperadas:
                    avisos.append(f"alumnos.txt línea {num}: columnas inválidas.")
                    continue
                try:
                    programa = crear_programa(partes[3])
                    notas = [float(x) for x in partes[4:]]
                    alumnos.append(Alumno(partes[0], partes[1], partes[2], programa, notas))
                except ValueError as exc:
                    avisos.append(f"alumnos.txt línea {num}: {exc}")
        return alumnos, avisos

    def guardar_alumnos(self, alumnos: list[Alumno]) -> None:
        lineas = [
            f"{a.cedula}, {a.nombre}, {a.correo}, {a.programa.nombre}, {a.notas_texto()}"
            for a in alumnos
        ]
        contenido = ("\n".join(lineas) + "\n") if lineas else ""
        self._escribir_atomico(self.ruta_alumnos, contenido)

    def cargar_profesores(self) -> tuple[list[Profesor], list[str]]:
        self._asegurar_archivos()
        profesores: list[Profesor] = []
        avisos: list[str] = []

        with self.ruta_profesores.open("r", encoding=CODIFICACION) as archivo:
            for num, linea in enumerate(archivo, start=1):
                linea = linea.strip()
                if not linea:
                    continue
                partes = [campo.strip() for campo in linea.split(",")]
                if len(partes) != 5:
                    avisos.append(f"profesores.txt línea {num}: columnas inválidas.")
                    continue
                profesores.append(Profesor(*partes))
        return profesores, avisos

    def guardar_profesores(self, profesores: list[Profesor]) -> None:
        lineas = [
            f"{p.cedula}, {p.nombre}, {p.correo}, {p.especialidad}, {p.materia}"
            for p in profesores
        ]
        contenido = ("\n".join(lineas) + "\n") if lineas else ""
        self._escribir_atomico(self.ruta_profesores, contenido)

    def exportar_certificados(self, graduandos: list[Alumno]) -> Path:
        lineas = [
            "=========================================",
            "REPORTE DE CERTIFICADOS PENDIENTES",
            "=========================================",
            f"Total de graduandos en cola: {len(graduandos)}",
            "",
        ]
        if not graduandos:
            lineas.extend(["No hay alumnos aprobados en este periodo.", ""])
        else:
            for pos, alumno in enumerate(graduandos, start=1):
                lineas.extend([
                    f"{pos}. [{alumno.cedula}] {alumno.nombre}",
                    f"   - Programa: {alumno.programa.nombre}",
                    f"   - Promedio Final: {alumno.promedio_texto()}",
                    f"   - Estatus: {alumno.estatus()}",
                    "",
                ])
        lineas.extend([
            "=========================================",
            "* Fin del reporte - Generado por SGA-DO *",
            "",
        ])
        self._escribir_atomico(self.ruta_certificados, "\n".join(lineas))
        return self.ruta_certificados