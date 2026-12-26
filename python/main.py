from gestor import GestorAcademico
from modelos import MAX_NOTAS, PROGRAMAS, ProgramaAcademico, crear_programa, formatear_numero

ERROR_NUMERICO = "Error: Ingrese un valor numérico válido"

def leer_texto(mensaje: str) -> str:
    while True:
        valor = input(mensaje).strip()
        if not valor:
            print("Error: Este campo no puede quedar vacío.")
        elif "," in valor:
            print("Error: No use comas (,) para no alterar la estructura de los archivos .txt.")
        else:
            return valor


def leer_correo(mensaje: str) -> str:
    while True:
        correo = leer_texto(mensaje)
        if " " not in correo and correo.count("@") == 1:
            usuario, dominio = correo.split("@")
            if usuario and "." in dominio and not dominio.startswith(".") and not dominio.endswith("."):
                return correo
        print("Error: Ingrese un correo electrónico válido (ej. usuario@dominio.com).")


def leer_entero(mensaje: str, minimo: int, maximo: int) -> int:
    while True:
        try:
            numero = int(input(mensaje).strip())
            if minimo <= numero <= maximo:
                return numero
            print(f"Error: Ingrese un número entre {minimo} y {maximo}.")
        except ValueError:
            print(ERROR_NUMERICO)


def leer_nota(mensaje: str) -> float | None:
    while True:
        entrada = input(mensaje).strip()
        if entrada.lower() == "cancelar":
            return None
        try:
            nota = float(entrada.replace(",", "."))
        except ValueError:
            print(ERROR_NUMERICO)
            continue

        # Permite registrar fuera de 0-20 con aviso para poder probar CP-02 (ej. teclear 45 y deshacer)
        if not 0.0 <= nota <= 20.0:
            print(
                f"[Advertencia] La nota {formatear_numero(nota)} está fuera del rango 0-20. "
                "Puede revertirla usando la Opción 4 (Deshacer)."
            )
        return nota


def leer_programa() -> ProgramaAcademico:
    opciones = [clave.capitalize() for clave in PROGRAMAS]
    print("\nSeleccione el Programa Académico:")
    for i, nombre in enumerate(opciones, start=1):
        print(f"  {i}. {nombre}")
    elegida = leer_entero(f"Opción de programa (1-{len(opciones)}): ", 1, len(opciones))
    return crear_programa(opciones[elegida - 1])


def mostrar_menu() -> None:
    print("\n==================================================")
    print("         SGA-DO: SISTEMA DIPLOMADOSONLINE")
    print("==================================================")
    print("1. Registrar Alumno")
    print("2. Registrar Profesor")
    print("3. Registrar Notas a un Alumno")
    print("4. Deshacer Último Registro de Nota")
    print("5. Generar Cola de Certificados")
    print("6. Mostrar Reporte General")
    print("7. Salir")
    print("==================================================")


def opcion_registrar_alumno(gestor: GestorAcademico) -> None:
    print("\n--- REGISTRAR ALUMNO ---")
    try:
        alumno = gestor.registrar_alumno(
            leer_texto("Cédula/ID: "),
            leer_texto("Nombre Completo: "),
            leer_correo("Correo Electrónico: "),
            leer_programa(),
        )
        print(f"\n[OK] Alumno guardado en alumnos.txt: {alumno}")
    except ValueError as exc:
        print(f"\nError: {exc}")


def opcion_registrar_profesor(gestor: GestorAcademico) -> None:
    print("\n--- REGISTRAR PROFESOR ---")
    try:
        prof = gestor.registrar_profesor(
            leer_texto("Cédula/ID: "),
            leer_texto("Nombre Completo: "),
            leer_correo("Correo Electrónico: "),
            leer_texto("Especialidad (ej. Python, Java, C++): "),
            leer_texto("Materia Asignada: "),
        )
        print(f"\n[OK] Profesor guardado en profesores.txt: {prof}")
    except ValueError as exc:
        print(f"\nError: {exc}")


def opcion_registrar_nota(gestor: GestorAcademico) -> None:
    print("\n--- REGISTRAR NOTAS A UN ALUMNO ---")
    cedula = leer_texto("Cédula/ID del alumno: ")
    alumno = gestor.buscar_alumno(cedula)
    if alumno is None:
        print(f"Error: No se encontró un alumno con cédula '{cedula.upper()}'.")
        return

    print(f"\nPerfil actual: {alumno}")
    for i, nota in enumerate(alumno.notas, start=1):
        print(f"  Nota {i}: {formatear_numero(nota)}")

    indice = alumno.indice_libre()
    if indice is not None:
        print(f"\nSe registrará en la posición disponible: Nota {indice + 1}")
    else:
        eleccion = leer_entero(
            f"\nLas {MAX_NOTAS} notas están cargadas. ¿Cuál desea reemplazar? (1-{MAX_NOTAS}, 0 cancelar): ",
            0,
            MAX_NOTAS,
        )
        if eleccion == 0:
            print("Operación cancelada.")
            return
        indice = eleccion - 1

    valor = leer_nota(f"Calificación para Nota {indice + 1} (o 'cancelar'): ")
    if valor is None:
        print("Operación cancelada.")
        return

    try:
        actualizado, accion = gestor.registrar_nota(alumno.cedula, indice, valor)
        print(
            f"\n[OK] Nota {accion.indice + 1} actualizada: "
            f"{formatear_numero(accion.anterior)} -> {formatear_numero(accion.nuevo)}"
        )
        print(f"Estado actualizado: {actualizado}")
    except (LookupError, IndexError) as exc:
        print(f"\nError: {exc}")


def opcion_deshacer_nota(gestor: GestorAcademico) -> None:
    print("\n--- DESHACER ÚLTIMO REGISTRO DE NOTA (LIFO) ---")
    try:
        accion = gestor.deshacer_nota()
    except LookupError as exc:
        print(f"Error: {exc}")
        return

    if accion is None:
        print("No hay cambios recientes de notas para deshacer.")
        return

    print(
        f"[OK] Revertido [{accion.cedula}] {accion.nombre} | Nota {accion.indice + 1}: "
        f"{formatear_numero(accion.nuevo)} -> {formatear_numero(accion.anterior)}"
    )
    print(f"Acciones restantes en la pila: {gestor.pendientes_deshacer}")


def opcion_generar_certificados(gestor: GestorAcademico) -> None:
    print("\n--- GENERAR COLA DE CERTIFICADOS (FIFO) ---")
    graduandos, ruta = gestor.generar_certificados()
    print(f"Total de graduandos procesados en cola FIFO: {len(graduandos)}")
    for pos, alumno in enumerate(graduandos, start=1):
        print(f"  {pos}. {alumno}")
    print(f"\n[OK] Exportado en: {ruta}")


def opcion_reporte_general(gestor: GestorAcademico) -> None:
    print("\n==================================================")
    print("            REPORTE GENERAL SGA-DO")
    print("==================================================")
    profesores, alumnos, avisos = gestor.reporte_general()
    for aviso in avisos:
        print(f"[Advertencia] {aviso}")

    print(f"\nPROFESORES ACTIVOS ({len(profesores)}):")
    for i, prof in enumerate(profesores, start=1):
        print(f"  {i}. {prof} | Correo: {prof.correo}")
    if not profesores:
        print("  (Sin profesores registrados)")

    print(f"\nALUMNOS REGISTRADOS ({len(alumnos)}):")
    for i, alumno in enumerate(alumnos, start=1):
        print(f"  {i}. {alumno} | Correo: {alumno.correo}")
    if not alumnos:
        print("  (Sin alumnos registrados)")
    print("==================================================")


def main() -> None:
    gestor = GestorAcademico()
    acciones = {
        1: opcion_registrar_alumno,
        2: opcion_registrar_profesor,
        3: opcion_registrar_nota,
        4: opcion_deshacer_nota,
        5: opcion_generar_certificados,
        6: opcion_reporte_general,
    }
    for aviso in gestor.avisos_carga:
        print(f"[Advertencia al iniciar] {aviso}")

    while True:
        try:
            mostrar_menu()
            try:
                opcion = int(input("Seleccione una opción (1-7): ").strip())
            except ValueError:
                print(ERROR_NUMERICO)
                continue

            if opcion == 7:
                gestor.cerrar()
                print("\nCambios guardados y memoria liberada. ¡Hasta luego!")
                break
            if opcion in acciones:
                acciones[opcion](gestor)
            else:
                print("Error: Seleccione una opción entre 1 y 7.")
        except (KeyboardInterrupt, EOFError):
            print("\nInterrupción detectada. Guardando y cerrando SGA-DO...")
            gestor.cerrar()
            break


if __name__ == "__main__":
    main()