from abc import ABC, abstractmethod
import math

MAX_NOTAS = 3
NOTA_MINIMA = 1.0
NOTA_MAXIMA = 20.0


def calcular_promedio(notas: list[float]) -> float:
    """Retorna el promedio aritmético de una lista de notas."""
    if not notas:
        return 0.0
    return sum(notas) / len(notas)


def formatear_promedio(notas: list[float]) -> str:
    """Trunca el promedio a 1 decimal (ej. 13.666 -> '13.6', evitando errores binarios)."""
    truncado = math.floor(calcular_promedio(notas) * 10 + 1e-9) / 10
    return f"{truncado:.1f}"


def formatear_numero(valor: float) -> str:
    """Convierte 10.0 en '10' y mantiene decimales reales como '14.5'."""
    return str(int(valor)) if valor == int(valor) else f"{valor:g}"


class ProgramaAcademico(ABC):
    """Clase base abstracta para todas las modalidades académicas."""

    def __init__(self, nombre: str, nota_minima: float) -> None:
        self.__nombre = nombre
        self.__nota_minima = nota_minima

    @property
    def nombre(self) -> str:
        return self.__nombre

    @property
    def nota_minima(self) -> float:
        return self.__nota_minima

    @abstractmethod
    def evaluar_aprobacion(self, notas: list[float]) -> bool:
        """Cada subclase define su propia regla de aprobación."""

    @abstractmethod
    def obtener_estatus(self, notas: list[float]) -> str:
        """Cada subclase devuelve el mensaje de estatus correspondiente."""

    def __str__(self) -> str:
        return self.__nombre


class Curso(ProgramaAcademico):
    """Aprueba si el promedio es mayor o igual a 10/20."""

    def __init__(self) -> None:
        super().__init__("Curso", 10.0)

    def evaluar_aprobacion(self, notas: list[float]) -> bool:
        return bool(notas) and calcular_promedio(notas) >= self.nota_minima

    def obtener_estatus(self, notas: list[float]) -> str:
        return "APROBADO" if self.evaluar_aprobacion(notas) else "REPROBADO"


class Diplomado(ProgramaAcademico):
    """Aprueba si el promedio es mayor o igual a 14/20."""

    def __init__(self) -> None:
        super().__init__("Diplomado", 14.0)

    def evaluar_aprobacion(self, notas: list[float]) -> bool:
        return bool(notas) and calcular_promedio(notas) >= self.nota_minima

    def obtener_estatus(self, notas: list[float]) -> str:
        return "APROBADO" if self.evaluar_aprobacion(notas) else "REPROBADO"


class Bootcamp(ProgramaAcademico):
    """No evalúa por promedio: ninguna nota individual puede ser menor a 14/20."""

    def __init__(self) -> None:
        super().__init__("Bootcamp", 14.0)

    def evaluar_aprobacion(self, notas: list[float]) -> bool:
        return bool(notas) and all(nota >= self.nota_minima for nota in notas)

    def obtener_estatus(self, notas: list[float]) -> str:
        if self.evaluar_aprobacion(notas):
            return "APROBADO (Cumple regla de ninguna nota < 14)"
        return "REPROBADO (Regla: Ninguna nota < 14)"


PROGRAMAS: dict[str, type[ProgramaAcademico]] = {
    "curso": Curso,
    "diplomado": Diplomado,
    "bootcamp": Bootcamp,
}


def crear_programa(nombre: str) -> ProgramaAcademico:
    """Crea la subclase polimórfica correspondiente sin usar cadenas de if/elif."""
    clase = PROGRAMAS.get(nombre.strip().lower())
    if clase is None:
        opciones = ", ".join(clave.capitalize() for clave in PROGRAMAS)
        raise ValueError(f"Programa '{nombre}' no válido. Opciones: {opciones}.")
    return clase()


class Persona:
    """Clase base con los datos comunes de alumnos y profesores."""

    def __init__(self, cedula: str, nombre: str, correo: str) -> None:
        self.__cedula = cedula.strip().upper()
        self.__nombre = nombre.strip()
        self.__correo = correo.strip()

    @property
    def cedula(self) -> str:
        return self.__cedula

    @property
    def nombre(self) -> str:
        return self.__nombre

    @property
    def correo(self) -> str:
        return self.__correo

    def __str__(self) -> str:
        return f"[{self.__cedula}] {self.__nombre} ({self.__correo})"


class Alumno(Persona):
    """Estudiante con un programa académico y hasta 3 calificaciones."""

    def __init__(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        programa: ProgramaAcademico,
        notas: list[float] | None = None,
    ) -> None:
        super().__init__(cedula, nombre, correo)
        self.__programa = programa
        lista = [float(n) for n in (notas or [])]
        if len(lista) > MAX_NOTAS:
            raise ValueError(f"Un alumno puede tener máximo {MAX_NOTAS} notas.")
        while len(lista) < MAX_NOTAS:
            lista.append(0.0)
        self.__notas = lista

    @property
    def programa(self) -> ProgramaAcademico:
        return self.__programa

    @property
    def notas(self) -> list[float]:
        return list(self.__notas)  # copia defensiva para proteger el encapsulamiento

    def indice_libre(self) -> int | None:
        """Retorna el índice de la primera nota en 0 (sin asignar), o None si está llena."""
        for i, nota in enumerate(self.__notas):
            if nota == 0.0:
                return i
        return None

    def asignar_nota(
        self, indice: int, valor: float, permitir_cero: bool = False
    ) -> float:
        """Guarda la nota (rango obligatorio 1-20) y devuelve el valor anterior."""
        if not 0 <= indice < MAX_NOTAS:
            raise IndexError(f"Índice inválido ({indice}). Use 0 a {MAX_NOTAS - 1}.")
        nota = float(valor)
        if not (NOTA_MINIMA <= nota <= NOTA_MAXIMA) and not (
            permitir_cero and nota == 0.0
        ):
            raise ValueError(
                f"La nota debe estar entre {formatear_numero(NOTA_MINIMA)} y "
                f"{formatear_numero(NOTA_MAXIMA)}."
            )
        anterior = self.__notas[indice]
        self.__notas[indice] = nota
        return anterior

    def promedio_texto(self) -> str:
        return formatear_promedio(self.__notas)

    def notas_texto(self) -> str:
        return ", ".join(formatear_numero(n) for n in self.__notas)

    def esta_aprobado(self) -> bool:
        return self.__programa.evaluar_aprobacion(self.__notas)

    def estatus(self) -> str:
        return self.__programa.obtener_estatus(self.__notas)

    def __str__(self) -> str:
        return (
            f"[{self.cedula}] {self.nombre} | {self.__programa.nombre} | "
            f"Notas: [{self.notas_texto()}] | Promedio: {self.promedio_texto()} | "
            f"{self.estatus()}"
        )


class Profesor(Persona):
    """Docente con especialidad técnica y materia asignada."""

    def __init__(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        materia: str,
    ) -> None:
        super().__init__(cedula, nombre, correo)
        self.__especialidad = especialidad.strip()
        self.__materia = materia.strip()

    @property
    def especialidad(self) -> str:
        return self.__especialidad

    @property
    def materia(self) -> str:
        return self.__materia

    def __str__(self) -> str:
        return (
            f"[{self.cedula}] {self.nombre} | "
            f"Esp.: {self.__especialidad} | Materia: {self.__materia}"
        )