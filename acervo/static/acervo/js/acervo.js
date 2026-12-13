/* SGD Acervo — interacción mínima, sin dependencias ni red externa. */
(function () {
  "use strict";

  const csrf = () => (document.cookie.match(/(?:^|; )csrftoken=([^;]+)/) || [])[1] || "";

  // Menú en pantallas pequeñas
  const app = document.querySelector(".app");
  document.querySelectorAll("[data-menu]").forEach((b) =>
    b.addEventListener("click", () => app && app.classList.toggle("abierto"))
  );
  if (app) app.addEventListener("click", (e) => {
    if (app.classList.contains("abierto") && !e.target.closest(".riel") && !e.target.closest("[data-menu]")) app.classList.remove("abierto");
  });

  // Verificación en sitio: resalta los lugares que cambiaron antes de guardar.
  document.querySelectorAll("select[data-inicial]").forEach((s) =>
    s.addEventListener("change", () => s.classList.toggle("cambiada", s.value !== s.dataset.inicial)));

  // Tema de este navegador: Auto, Claro u Oscuro. Se guarda solo aquí; el de Configuración es el de partida.
  const raiz = document.documentElement;
  const selector = document.querySelector(".selector-tema");
  const marcarTema = () => selector && selector.querySelectorAll("[data-tema-opcion]").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.temaOpcion === raiz.getAttribute("data-tema"))));
  if (selector) {
    selector.addEventListener("click", (e) => {
      const b = e.target.closest("[data-tema-opcion]");
      if (!b) return;
      const tema = b.dataset.temaOpcion;
      raiz.setAttribute("data-tema", tema);
      try {
        if (tema === selector.dataset.temaSistema) localStorage.removeItem("sgd-tema");
        else localStorage.setItem("sgd-tema", tema);
      } catch (err) { /* sin almacenamiento local: vale solo para esta página */ }
      marcarTema();
    });
    marcarTema();
  }

  // Formularios que se envían con fetch (iluminar / apagar) sin recargar
  document.querySelectorAll("form[data-fetch]").forEach((f) =>
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const boton = f.querySelector("button");
      if (boton) boton.disabled = true;
      try {
        const r = await fetch(f.action, {
          method: "POST", body: new FormData(f),
          headers: { "X-CSRFToken": csrf(), "X-Requested-With": "fetch" }, credentials: "same-origin",
        });
        pintar(await r.json());
      } catch (err) {
        console.warn(err);
      } finally {
        if (boton) boton.disabled = false;
      }
    })
  );

  // Estado de las luces y vista de sala animada.
  // La pantalla siempre muestra lo mismo que la estantería física; sin hardware,
  // la animación es la guía: una linterna recorre la sala hasta la caja.
  const muros = document.querySelectorAll("[data-muro]");
  const avisos = document.querySelectorAll("[data-estado-luz]");
  const sinMovimiento = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const TITULOS = {
    ubicacion: "Aquí está", varias: "Otra coincidencia", en_consulta: "Aquí está, pero en consulta",
    restringido: "Aquí está · acceso restringido", intervencion: "Aquí está · en restauración",
  };
  let temporizador = null;
  let firma = "";
  let ultimo = null;

  function principal(muro, cajas) {
    let mejor = null, orden = Infinity;
    muro.querySelectorAll(".caja-vis[data-caja]").forEach((c) => {
      const info = cajas[c.dataset.caja];
      const o = info ? (typeof info.orden === "number" ? info.orden : 0) : Infinity;
      if (o < orden) { orden = o; mejor = c; }
    });
    return mejor;
  }

  function geometria(escena, caja) {
    const re = escena.getBoundingClientRect(), rc = caja.getBoundingClientRect();
    return {
      w: re.width, h: re.height,
      x: rc.left - re.left + rc.width / 2, y: rc.top - re.top + rc.height / 2,
      top: rc.top - re.top, bottom: rc.bottom - re.top, cw: rc.width, ch: rc.height,
    };
  }

  function ponerHaz(haz, x, y, r) {
    haz.style.width = haz.style.height = `${Math.round(r * 2)}px`;
    haz.style.setProperty("--hx", `${Math.round(x - r)}px`);
    haz.style.setProperty("--hy", `${Math.round(y - r)}px`);
  }

  function ponerGlobo(muro, escena, caja, info, g) {
    const globo = muro.querySelector(".globo");
    if (!globo) return;
    globo.querySelector("[data-globo-titulo]").textContent = TITULOS[info.clave] || "Aquí está";
    globo.querySelector("[data-globo-texto]").textContent =
      `${caja.dataset.signatura} · caja ${caja.dataset.numero}${caja.dataset.sigla ? " " + caja.dataset.sigla : ""} · posición ${caja.dataset.posicion}`;
    globo.style.setProperty("--c", info.color);
    globo.hidden = false;
    const gw = globo.offsetWidth, gh = globo.offsetHeight;
    const izq = Math.max(6, Math.min(g.x - gw / 2, g.w - gw - 6));
    const arriba = g.top - gh - 14;
    const abajo = arriba < 4;
    globo.classList.toggle("abajo", abajo);
    globo.style.left = `${Math.round(izq)}px`;
    globo.style.top = `${Math.round(abajo ? g.bottom + 14 : arriba)}px`;
    globo.style.setProperty("--flecha", `${Math.round(g.x - izq)}px`);
  }

  function ponerRuta(muro, caja, info, total) {
    const ruta = muro.querySelector("[data-ruta]");
    if (!ruta) return;
    ruta.style.setProperty("--c", info.color);
    // Signatura ES-CU-EN (P11, P30): estante, cuerpo y entrepaño; luego la caja.
    const sigla = caja.dataset.subseccion ? ` (${caja.dataset.subseccion})` : "";
    const pasos = [`Depósito ${caja.dataset.deposito}`, caja.dataset.signatura, `Caja ${caja.dataset.numero}${sigla}`];
    ruta.textContent = "";
    pasos.forEach((t, i) => {
      // paso y separador van juntos para que «›» nunca quede solo al inicio de una línea
      const par = document.createElement("span");
      par.className = "par";
      const p = document.createElement("span");
      p.className = "paso" + (i === pasos.length - 1 ? " final" : "");
      p.style.setProperty("--i", i);
      p.textContent = t;
      par.append(p);
      if (i < pasos.length - 1) { const s = document.createElement("span"); s.className = "sep"; s.textContent = "›"; s.style.setProperty("--i", i); s.setAttribute("aria-hidden", "true"); par.append(s); }
      ruta.append(par);
    });
    if (total > 1) {
      const m = document.createElement("span");
      m.className = "mas";
      m.textContent = `Hay resultados en ${total - 1} caja${total === 2 ? "" : "s"} más, señalada${total === 2 ? "" : "s"} en la estantería.`;
      ruta.append(m);
    }
  }

  function limpiar(muro) {
    clearTimeout(muro._llegada);
    muro.classList.remove("guiando");
    muro.querySelectorAll(".llego").forEach((c) => c.classList.remove("llego"));
    const globo = muro.querySelector(".globo");
    if (globo) globo.hidden = true;
    const ruta = muro.querySelector("[data-ruta]");
    if (ruta) ruta.textContent = "";
  }

  // Recorrido: la sala se oscurece, la linterna sale desde la entrada (abajo,
  // al centro) y llega a la caja; la caja sobresale y aparecen el globo y la ruta.
  function guiar(muro, estado, animar) {
    const escena = muro.querySelector("[data-escena]");
    const haz = muro.querySelector(".haz");
    limpiar(muro);
    if (!escena || !haz || !estado || !estado.activo) return;
    const cajas = estado.cajas || {};
    const caja = principal(muro, cajas);
    if (!caja) return;
    const info = cajas[caja.dataset.caja];
    const total = Object.keys(cajas).length;

    // Las coordenadas son de la escena completa; si la pared es más ancha que su
    // contenedor, la vista se desplaza hasta el estante mientras avanza la linterna.
    const vista = muro.querySelector("[data-vista]") || muro;
    const g = geometria(escena, caja);
    const desplaza = vista.scrollWidth > vista.clientWidth;
    const destino = Math.max(0, Math.min(g.x - vista.clientWidth / 2, vista.scrollWidth - vista.clientWidth));
    const radioFinal = Math.max(g.cw, g.ch) * 2.1; // la linterna ilumina la caja y sus vecinas
    const llegar = () => {
      caja.classList.add("llego");
      ponerGlobo(muro, escena, caja, info, g);
      ponerRuta(muro, caja, info, total);
    };
    haz.classList.remove("mueve");
    if (!animar || sinMovimiento) {
      if (desplaza) vista.scrollLeft = destino;
      ponerHaz(haz, g.x, g.y, radioFinal);
      muro.classList.add("guiando");
      llegar();
      return;
    }
    // Parte de la entrada: abajo, en el centro de lo que se está viendo.
    ponerHaz(haz, vista.scrollLeft + vista.clientWidth / 2, g.h - 10, Math.max(vista.clientWidth, g.h) * 0.42);
    void haz.offsetWidth; // fija el punto de partida antes de animar
    muro.classList.add("guiando");
    requestAnimationFrame(() => {
      haz.classList.add("mueve");
      ponerHaz(haz, g.x, g.y, radioFinal);
      if (desplaza) vista.scrollTo({ left: destino, behavior: "smooth" });
    });
    muro._llegada = setTimeout(llegar, 1150);
  }

  function pintar(estado) {
    if (!estado || estado.error === "No autorizado") return;
    ultimo = estado;
    const cajas = estado.cajas || {};
    muros.forEach((m) =>
      m.querySelectorAll(".caja-vis[data-caja]").forEach((c) => {
        const info = cajas[c.dataset.caja];
        c.classList.toggle("encendida", !!info);
        c.classList.toggle("parpadeo", !!info && info.clave === "restringido");
        if (info) c.style.setProperty("--c", info.color); else c.style.removeProperty("--c");
      })
    );
    const nueva = estado.activo ? Object.keys(cajas).sort().join(",") + "|" + (estado.desde || estado.mensaje || "") : "";
    if (nueva !== firma) {
      firma = nueva;
      muros.forEach((m) => guiar(m, estado, true));
    }
    avisos.forEach((a) => {
      a.classList.toggle("activo", !!estado.activo);
      const t = a.querySelector("[data-texto]");
      if (t) {
        const n = Object.keys(cajas).length;
        t.textContent = !estado.activo ? "Ninguna caja señalada."
          : estado.local ? `${n} caja${n === 1 ? "" : "s"} señalada${n === 1 ? "" : "s"} en la vista de sala.`
          : `${n} caja${n === 1 ? "" : "s"} señalada${n === 1 ? "" : "s"}. Se apaga${n === 1 ? "" : "n"} en ${estado.restante} s.`;
      }
      const r = a.querySelector("[data-repetir]");
      if (r) r.hidden = !(estado.activo && muros.length);
      const e = a.querySelector("[data-error]");
      if (e) e.textContent = estado.error || "";
    });
    clearTimeout(temporizador);
    // Una vista previa local (consulta pública) no se reemplaza con el estado compartido.
    if (estado.local) return;
    if (muros.length || avisos.length) temporizador = setTimeout(consultar, estado.activo ? 1500 : 5000);
  }

  async function consultar() {
    try {
      const r = await fetch("/led/estado.json", { credentials: "same-origin" });
      pintar(await r.json());
    } catch (e) {
      temporizador = setTimeout(consultar, 8000);
    }
  }
  // Sin búsqueda activa, la pared se encuadra en el primer estante que tiene cajas registradas.
  muros.forEach((m) => {
    const vista = m.querySelector("[data-vista]");
    const modulo = m.querySelector(".modulo[data-tiene-cajas]");
    if (vista && modulo && vista.scrollWidth > vista.clientWidth)
      vista.scrollLeft = modulo.offsetLeft + modulo.offsetWidth / 2 - vista.clientWidth / 2;
  });
  if (muros.length || avisos.length) {
    const inicial = document.getElementById("estado-led-inicial");
    if (inicial) pintar(JSON.parse(inicial.textContent)); else consultar();
  }
  document.querySelectorAll("[data-repetir]").forEach((b) =>
    b.addEventListener("click", () => muros.forEach((m) => guiar(m, ultimo, true)))
  );
  let redimension = null;
  window.addEventListener("resize", () => {
    clearTimeout(redimension);
    redimension = setTimeout(() => { if (ultimo && ultimo.activo) muros.forEach((m) => guiar(m, ultimo, false)); }, 200);
  });

  // Confirmaciones
  document.querySelectorAll("[data-confirmar]").forEach((el) =>
    el.addEventListener("click", (e) => { if (!confirm(el.dataset.confirmar)) e.preventDefault(); })
  );

  // Hojas para imprimir (ficha, mi lista, verificación, rótulos)
  document.querySelectorAll("[data-imprimir]").forEach((b) => b.addEventListener("click", () => window.print()));

  // Casilla «todos» de una tabla: marca o desmarca las casillas con ese nombre (mover documentos de caja).
  document.querySelectorAll("[data-todos]").forEach((t) => t.addEventListener("change", () =>
    document.querySelectorAll(`input[type="checkbox"][name="${t.dataset.todos}"]`).forEach((c) => { c.checked = t.checked; })));

  // Búsqueda avanzada: agregar condiciones (sin JS se muestran tres filas)
  document.querySelectorAll("[data-avanzada]").forEach((f) => {
    const boton = f.querySelector("[data-agregar-fila]");
    const filas = f.querySelector("[data-filas]");
    if (!boton || !filas) return;
    boton.hidden = false;
    boton.addEventListener("click", () => {
      const modelo = filas.querySelectorAll("[data-fila]")[1] || filas.querySelector("[data-fila]");
      const nueva = modelo.cloneNode(true);
      const n = filas.querySelectorAll("[data-fila]").length + 1;
      nueva.querySelectorAll("input[type=search]").forEach((i) => { i.value = ""; });
      nueva.querySelectorAll("[id]").forEach((el) => { el.id = el.id.replace(/\d+$/, n); });
      nueva.querySelectorAll("label[for]").forEach((el) => { el.htmlFor = el.htmlFor.replace(/\d+$/, n); });
      filas.append(nueva);
      const campo = nueva.querySelector("input[type=search]");
      if (campo) campo.focus();
    });
  });

  // Ficha: copiar el enlace permanente
  document.querySelectorAll("[data-copiar]").forEach((b) =>
    b.addEventListener("click", async () => {
      const texto = b.dataset.copiar;
      try {
        await navigator.clipboard.writeText(texto);
        b.textContent = "Enlace copiado";
      } catch (e) {
        window.prompt("Copie el enlace permanente:", texto);
      }
    })
  );

  // Vista previa de colores en configuración
  document.querySelectorAll("input[type=color][data-var]").forEach((i) =>
    i.addEventListener("input", () => document.documentElement.style.setProperty(i.dataset.var, i.value))
  );
})();
