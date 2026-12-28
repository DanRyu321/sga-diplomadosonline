from collections import deque
from dataclasses import dataclass
from pathlib import Path

from modelos import Alumno, Profesor, ProgramaAcademico
from persistencia import PersistenciaArchivos


@dataclass(frozen=True)
class AccionNota:
    """Registro inmutable de un cambio de nota para poder deshacerlo."""

    cedula: str
    nombre: str
    indice: int
    anterior: float
    nuevo: float


class Pila:
    """Estructura LIFO (Last In, First Out) para la función Deshacer."""

    def __init__(self) -> None:
        self.__items: list[AccionNota] = []

    def apilar(self, accion: AccionNota) -> None:
        self.__items.append(accion)

    def desapilar(self) -> AccionNota | None:
        return self.__items.pop() if self.__items else None

    def tamano(self) -> int:
        return len(self.__items)

    def limpiar(self) -> None:
        self.__items.clear()


class Cola:
    """Estructura FIFO (First In, First Out) para procesar certificados."""

    def __init__(self) -> None:
        self.__items: deque[Alumno] = deque()

    def encolar(self, alumno: Alumno) -> None:
        self.__items.append(alumno)

    def desencolar(self) -> Alumno | None:
        return self.__items.popleft() if self.__items else None

    def esta_vacia(self) -> bool:
        return not self.__items

    def limpiar(self) -> None:
        self.__items.clear()


class GestorAcademico:
    """Coordina las listas en memoria, la Pila, la Cola y la persistencia."""

    def __init__(self, persistencia: PersistenciaArchivos | None = None) -> None:
        self.__repo = persistencia or PersistenciaArchivos()
        self.__alumnos: list[Alumno] = []
        self.__profesores: list[Profesor] = []
        self.__pila_deshacer = Pila()
        self.__cola_certificados = Cola()
        self.avisos_carga: list[str] = []
        self.recargar()

    def recargar(self) -> None:
        alumnos, adv_a = self.__repo.cargar_alumnos()
        profesores, adv_p = self.__repo.cargar_profesores()
        self.__alumnos = alumnos
        self.__profesores = profesores
        self.avisos_carga = adv_a + adv_p

    @property
    def pendientes_deshacer(self) -> int:
        return self.__pila_deshacer.tamano()

    def _verificar_cedula_libre(self, cedula: str) -> str:
        clave = cedula.strip().upper()
        for a in self.__alumnos:
            if a.cedula == clave:
                raise ValueError(f"La cédula '{clave}' ya está registrada como Alumno.")
        for p in self.__profesores:
            if p.cedula == clave:
                raise ValueError(f"La cédula '{clave}' ya está registrada como Profesor.")
        return clave

    def buscar_alumno(self, cedula: str) -> Alumno | None:
        clave = cedula.strip().upper()
        for alumno in self.__alumnos:
            if alumno.cedula == clave:
                return alumno
        # Respaldo: vuelve a leer el disco por si alumnos.txt cambió externamente
        self.__alumnos, _ = self.__repo.cargar_alumnos()
        for alumno in self.__alumnos:
            if alumno.cedula == clave:
                return alumno
        return None

    def registrar_alumno(
        self, cedula: str, nombre: str, correo: str, programa: ProgramaAcademico
    ) -> Alumno:
        clave = self._verificar_cedula_libre(cedula)
        alumno = Alumno(clave, nombre, correo, programa, [0.0, 0.0, 0.0])
        self.__alumnos.append(alumno)
        self.__repo.guardar_alumnos(self.__alumnos)
        return alumno

    def registrar_profesor(
        self, cedula: str, nombre: str, correo: str, especialidad: str, materia: str
    ) -> Profesor:
        clave = self._verificar_cedula_libre(cedula)
        profesor = Profesor(clave, nombre, correo, especialidad, materia)
        self.__profesores.append(profesor)
        self.__repo.guardar_profesores(self.__profesores)
        return profesor

    def registrar_nota(
        self, cedula: str, indice: int, valor: float
    ) -> tuple[Alumno, AccionNota]:
        alumno = self.buscar_alumno(cedula)
        if alumno is None:
            raise LookupError(f"No existe un alumno con la cédula '{cedula.strip().upper()}'.")
        anterior = alumno.asignar_nota(indice, valor)
        self.__repo.guardar_alumnos(self.__alumnos)
        accion = AccionNota(alumno.cedula, alumno.nombre, indice, anterior, float(valor))
        self.__pila_deshacer.apilar(accion)
        return alumno, accion

    def deshacer_nota(self) -> AccionNota | None:
        accion = self.__pila_deshacer.desapilar()
        if accion is None:
            return None
        alumno = self.buscar_alumno(accion.cedula)
        if alumno is None:
            raise LookupError(f"El alumno '{accion.cedula}' ya no está en alumnos.txt.")
        alumno.asignar_nota(accion.indice, accion.anterior, permitir_cero=True)
        self.__repo.guardar_alumnos(self.__alumnos)
        return accion

    def generar_certificados(self) -> tuple[list[Alumno], Path]:
        self.recargar()
        self.__cola_certificados.limpiar()
        for alumno in self.__alumnos:
            if alumno.esta_aprobado():
                self.__cola_certificados.encolar(alumno)

        graduandos: list[Alumno] = []
        while not self.__cola_certificados.esta_vacia():
            siguiente = self.__cola_certificados.desencolar()
            if siguiente is not None:
                graduandos.append(siguiente)

        ruta = self.__repo.exportar_certificados(graduandos)
        return graduandos, ruta

    def reporte_general(self) -> tuple[list[Profesor], list[Alumno], list[str]]:
        self.recargar()
        return list(self.__profesores), list(self.__alumnos), list(self.avisos_carga)

    def cerrar(self) -> None:
        self.__repo.guardar_alumnos(self.__alumnos)
        self.__repo.guardar_profesores(self.__profesores)
        self.__alumnos.clear()
        self.__profesores.clear()
        self.__pila_deshacer.limpiar()
        self.__cola_certificados.limpiar()