"""Generador de paletas de colores con menú, guardado y selector propio."""
import colorsys
import json
import math
import random
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

ARCHIVO = Path(__file__).with_name("paletas.json")
FONDO, TEXTO, BOTON, HOVER = "#FAFAF8", "#140E21", "#EEEDE9", "#DEDCD6"

# ===== PERSONALIZACIÓN =====
LETRA = "Jost"          # fuente de títulos y botones
LETRA_CODIGO = "Questrial"    # fuente de los códigos de color
CARPETA = Path(__file__).parent / "visual"
IMAGEN_MENU = "MENU.png"     # fondo del menú (850x680)
# Cada botón es un PNG transparente de 850x680, con el botón ya ubicado.
# Los números son el recorte: (izquierda, arriba, derecha, abajo)
BOTONES_MENU = {
    "Nueva paleta": ("nueva.png", (306, 219, 544, 270)),
    "Elegir mis colores": ("elegir.png", (306, 283, 544, 333)),
    "Mis paletas": ("guardadas.png", (306, 347, 544, 399)),
    "Salir": ("salir.png", (306, 410, 544, 461)),
}
# ===========================

FUENTE = (LETRA, 12)
MAXIMO = 9
RADIO = 120


def color_aleatorio():
    return f"#{random.randint(0, 0xFFFFFF):06X}"


def color_de_texto(fondo):
    r, g, b = (int(fondo[i:i + 2], 16) for i in (1, 3, 5))
    return "#000000" if (r * 299 + g * 587 + b * 114) / 1000 > 128 else "#FFFFFF"


def hsv_a_hex(h, s, v):
    return "#" + "".join(f"{round(c * 255):02X}"
                         for c in colorsys.hsv_to_rgb(h, s, v))


def cargar_paletas():
    if not ARCHIVO.exists():
        return []
    return json.loads(ARCHIVO.read_text(encoding="utf-8"))


def escribir_paletas(paletas):
    ARCHIVO.write_text(json.dumps(paletas, indent=2, ensure_ascii=False),
                       encoding="utf-8")


IMAGENES = {}  # Tkinter necesita que se guarde una referencia


def cargar_imagen(nombre):
    """Devuelve la imagen si el archivo existe; si no, None."""
    ruta = CARPETA / nombre
    if nombre not in IMAGENES and ruta.is_file():
        IMAGENES[nombre] = tk.PhotoImage(file=ruta)
    return IMAGENES.get(nombre)


def recortar(imagen, caja):
    """Copia solo la parte de la imagen que ocupa el botón."""
    parte = tk.PhotoImage()
    parte.tk.call(parte, "copy", imagen, "-from", *caja)
    return parte


def boton(padre, texto, accion, ancho=None):
    """Label con aspecto de botón plano (funciona igual en todos los sistemas)."""
    b = tk.Label(padre, text=texto, font=FUENTE, bg=BOTON, fg=TEXTO,
                 padx=16, pady=9, cursor="hand2", width=ancho)
    b.bind("<Button-1>", lambda e: accion())
    b.bind("<Enter>", lambda e: b.config(bg=HOVER))
    b.bind("<Leave>", lambda e: b.config(bg=BOTON))
    return b


class Columna:
    def __init__(self, padre, posicion, color, bloqueado, mover):
        self.color, self.bloqueado = color, bloqueado
        self.marco = tk.Frame(padre)
        self.marco.grid(row=0, column=posicion, sticky="nsew")
        self.boton = tk.Label(self.marco, font=(LETRA, 15), cursor="hand2")
        self.boton.pack(side="bottom", pady=(5, 25))
        self.boton.bind("<Button-1>", lambda e: self.alternar())
        self.codigo = tk.Label(self.marco, font=(LETRA_CODIGO, 12, "bold"),
                               cursor="hand2")
        self.codigo.pack(side="bottom", pady=5)
        self.codigo.bind("<Button-1>", lambda e: self.copiar())
        self.flechas = []
        fila = tk.Frame(self.marco)
        fila.pack(side="bottom")
        self.fila = fila
        for texto, paso in (("◀", -1), ("▶", 1)):
            flecha = tk.Label(fila, text=texto, padx=8, cursor="hand2")
            flecha.pack(side="left")
            flecha.bind("<Button-1>", lambda e, d=paso: mover(posicion, d))
            self.flechas.append(flecha)
        self.pintar()

    def pintar(self):
        if not self.marco.winfo_exists():  # la pantalla ya se cerró
            return
        texto = color_de_texto(self.color)
        self.marco.config(bg=self.color)
        self.codigo.config(text=self.color, bg=self.color, fg=texto)
        self.boton.config(text="🔒" if self.bloqueado else "🔓",
                          bg=self.color, fg=texto)
        self.fila.config(bg=self.color)
        for flecha in self.flechas:
            flecha.config(bg=self.color, fg=texto)

    def generar(self):
        if not self.bloqueado:
            self.color = color_aleatorio()
            self.pintar()

    def alternar(self):
        self.bloqueado = not self.bloqueado
        self.pintar()

    def copiar(self):
        self.marco.clipboard_clear()
        self.marco.clipboard_append(self.color)
        self.codigo.config(text="¡Copiado!")
        self.marco.after(800, self.pintar)


class App:
    def __init__(self, ventana):
        self.ventana = ventana
        self.columnas = []
        self.pantalla = None
        self.rueda = self.crear_rueda()
        ventana.bind("<space>", lambda e: self.generar())
        for i in range(1, MAXIMO + 1):
            ventana.bind(str(i), lambda e, n=i - 1: self.bloquear(n))
        self.menu()

    def nueva_pantalla(self):
        if self.pantalla:
            self.pantalla.destroy()
        self.columnas = []
        self.pantalla = tk.Frame(self.ventana, bg=FONDO)
        self.pantalla.pack(fill="both", expand=True)
        return self.pantalla

    def titulo(self, padre, texto):
        tk.Label(padre, text=texto, font=(LETRA, 22), bg=FONDO,
                 fg=TEXTO).pack(pady=(30, 20))

    # ---------- Menú ----------
    def menu(self):
        p = self.nueva_pantalla()
        acciones = {"Nueva paleta": self.preguntar_cantidad,
                    "Elegir mis colores": self.selector,
                    "Mis paletas": self.guardadas,
                    "Salir": self.ventana.destroy}
        fondo = cargar_imagen(IMAGEN_MENU)
        imagenes = {t: cargar_imagen(n) for t, (n, _) in BOTONES_MENU.items()}

        if not fondo or not all(imagenes.values()):
            print("No encontré todas las imágenes. Tienen que estar en:", CARPETA)
            centro = tk.Frame(p, bg=FONDO)
            centro.place(relx=0.5, rely=0.5, anchor="center")
            self.titulo(centro, "paletas")
            for texto, accion in acciones.items():
                boton(centro, texto, accion, ancho=20).pack(pady=5)
            return

        lienzo = tk.Canvas(p, width=850, height=680, bd=0,
                           highlightthickness=0, bg=FONDO)
        lienzo.place(relx=0.5, rely=0.5, anchor="center")
        lienzo.create_image(0, 0, image=fondo, anchor="nw")
        self.recortes = []
        for texto, (_, caja) in BOTONES_MENU.items():
            recorte = recortar(imagenes[texto], caja)
            self.recortes.append(recorte)
            item = lienzo.create_image(caja[0], caja[1], image=recorte,
                                       anchor="nw")
            lienzo.tag_bind(item, "<Button-1>",
                            lambda e, a=acciones[texto]: a())
            lienzo.tag_bind(item, "<Enter>",
                            lambda e: lienzo.config(cursor="hand2"))
            lienzo.tag_bind(item, "<Leave>",
                            lambda e: lienzo.config(cursor=""))

    def preguntar_cantidad(self):
        n = simpledialog.askinteger(
            "Nueva paleta", f"¿Cuántos colores? (2 a {MAXIMO})",
            parent=self.ventana, minvalue=2, maxvalue=MAXIMO)
        if n:
            self.paleta([color_aleatorio() for _ in range(n)])

    # ---------- Paleta ----------
    def paleta(self, colores, bloqueados=False):
        p = self.nueva_pantalla()
        barra = tk.Frame(p, bg=FONDO)
        barra.pack(side="bottom", fill="x", pady=10)
        centro = tk.Frame(barra, bg=FONDO)
        centro.pack()
        for texto, accion in (("← Menú", self.menu),
                              ("Generar (Espacio)", self.generar),
                              ("Guardar", self.guardar)):
            boton(centro, texto, accion).pack(side="left", padx=5)
        zona = tk.Frame(p)
        zona.pack(fill="both", expand=True)
        zona.rowconfigure(0, weight=1)
        for i, color in enumerate(colores):
            zona.columnconfigure(i, weight=1, uniform="color")
            self.columnas.append(Columna(zona, i, color, bloqueados, self.mover))

    def mover(self, i, paso):
        """Intercambia un color (y su candado) con el de al lado."""
        j = i + paso
        if not 0 <= j < len(self.columnas):
            return
        a, b = self.columnas[i], self.columnas[j]
        a.color, b.color = b.color, a.color
        a.bloqueado, b.bloqueado = b.bloqueado, a.bloqueado
        a.pintar()
        b.pintar()

    def generar(self):
        for columna in self.columnas:
            columna.generar()

    def bloquear(self, n):
        if n < len(self.columnas):
            self.columnas[n].alternar()

    def guardar(self):
        nombre = simpledialog.askstring("Guardar", "Nombre de la paleta:",
                                        parent=self.ventana)
        if not nombre or not nombre.strip():
            return
        try:
            paletas = cargar_paletas()
            paletas.append({"nombre": nombre.strip(),
                            "colores": [c.color for c in self.columnas]})
            escribir_paletas(paletas)
            messagebox.showinfo("Listo", "Paleta guardada.")
        except (OSError, ValueError) as error:
            messagebox.showerror("Error", f"No se pudo guardar:\n{error}")

    # ---------- Guardadas ----------
    def guardadas(self):
        try:
            paletas = cargar_paletas()
        except (OSError, ValueError) as error:
            messagebox.showerror("Error", f"No se pudo leer el archivo:\n{error}")
            return
        p = self.nueva_pantalla()
        self.titulo(p, "mis paletas")
        lista = tk.Listbox(p, font=FUENTE, height=8, width=35, relief="flat",
                           bg="white", fg=TEXTO, activestyle="none")
        lista.pack()
        for paleta in paletas:
            lista.insert("end", paleta["nombre"])
        vista = tk.Canvas(p, width=450, height=50, bg=FONDO,
                          highlightthickness=0)
        vista.pack(pady=15)

        def elegida():
            seleccion = lista.curselection()
            return seleccion[0] if seleccion else None

        def mostrar(evento=None):
            vista.delete("all")
            i = elegida()
            if i is None:
                return
            colores = paletas[i]["colores"]
            ancho = 450 / len(colores)
            for j, color in enumerate(colores):
                vista.create_rectangle(j * ancho, 0, (j + 1) * ancho, 50,
                                       fill=color, width=0)

        def abrir():
            if elegida() is not None:
                self.paleta(paletas[elegida()]["colores"])

        def borrar():
            i = elegida()
            if i is None or not messagebox.askyesno("Borrar", "¿Borrar paleta?"):
                return
            del paletas[i]
            escribir_paletas(paletas)
            self.guardadas()

        lista.bind("<<ListboxSelect>>", mostrar)
        fila = tk.Frame(p, bg=FONDO)
        fila.pack()
        for texto, accion in (("← Menú", self.menu), ("Abrir", abrir),
                              ("Borrar", borrar)):
            boton(fila, texto, accion).pack(side="left", padx=5)

    # ---------- Selector de color ----------
    def crear_rueda(self):
        """Dibuja el círculo cromático píxel por píxel (una sola vez)."""
        lado = RADIO * 2
        imagen = tk.PhotoImage(width=lado, height=lado)
        for y in range(lado):
            for x in range(lado):
                dx, dy = x - RADIO, y - RADIO
                distancia = math.hypot(dx, dy)
                if distancia <= RADIO:
                    tono = (math.atan2(-dy, dx) / math.tau) % 1
                    imagen.put(hsv_a_hex(tono, distancia / RADIO, 1), (x, y))
        return imagen

    def selector(self):
        p = self.nueva_pantalla()
        elegidos = []
        tono_sat = [0.0, 0.0]
        brillo = tk.DoubleVar(value=100)

        def actual():
            return hsv_a_hex(*tono_sat, brillo.get() / 100)

        def actualizar(evento=None):
            color = actual()
            muestra.config(bg=color, fg=color_de_texto(color), text=color)

        def tocar(e):
            dx, dy = e.x - RADIO, e.y - RADIO
            tono_sat[0] = (math.atan2(-dy, dx) / math.tau) % 1
            tono_sat[1] = min(math.hypot(dx, dy) / RADIO, 1)
            actualizar()

        def dibujar_elegidos():
            tira.delete("all")
            for i, color in enumerate(elegidos):
                tira.create_rectangle(i * 45, 0, i * 45 + 40, 40,
                                      fill=color, width=0)

        def agregar():
            if len(elegidos) < MAXIMO:
                elegidos.append(actual())
                dibujar_elegidos()

        def quitar():
            if elegidos:
                elegidos.pop()
                dibujar_elegidos()

        def ver():
            if elegidos:
                self.paleta(elegidos, bloqueados=True)
            else:
                messagebox.showinfo("Falta algo", "Agregá al menos un color.")

        self.titulo(p, "elegí tus colores")
        circulo = tk.Canvas(p, width=RADIO * 2, height=RADIO * 2, bg=FONDO,
                            highlightthickness=0, cursor="crosshair")
        circulo.pack()
        tk.Label(p, text="Hacé clic en el círculo, ajustá el brillo y tocá Agregar",
                 font=FUENTE, bg=FONDO, fg=TEXTO).pack()
        circulo.create_image(0, 0, image=self.rueda, anchor="nw")
        circulo.bind("<Button-1>", tocar)
        circulo.bind("<B1-Motion>", tocar)
        tk.Scale(p, from_=0, to=100, orient="horizontal", variable=brillo,
                 label="Brillo", length=240, bg=FONDO, fg=TEXTO,
                 highlightthickness=0, command=actualizar).pack(pady=8)
        muestra = tk.Label(p, font=(LETRA_CODIGO, 14, "bold"), width=20, pady=8)
        muestra.pack()
        tira = tk.Canvas(p, width=MAXIMO * 45, height=40, bg=FONDO,
                         highlightthickness=0)
        tira.pack(pady=10)
        fila = tk.Frame(p, bg=FONDO)
        fila.pack()
        for texto, accion in (("← Menú", self.menu), ("Agregar", agregar),
                              ("Quitar último", quitar), ("Ver paleta", ver)):
            boton(fila, texto, accion).pack(side="left", padx=5)
        actualizar()


def main():
    ventana = tk.Tk()
    ventana.title("Generador de paletas")
    ventana.geometry("850x680")
    ventana.minsize(750, 650)
    ventana.configure(bg=FONDO)
    App(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()