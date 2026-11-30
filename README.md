# 💫 Feliz 6 meses · Nuestro universo

Un viaje interactivo por capítulos, hecho en **Python** (se ejecuta en el navegador con
[PyScript](https://pyscript.net) y se dibuja en un `<canvas>`). Entre capítulo y capítulo hay un
salto por el hiperespacio, y cada título aparece en el centro antes de empezar.

| | Capítulo | Qué hace ella |
|---|---|---|
| 0 | **El sobre** | Toca el sello de lacre: se rompe, se abre el sobre y empieza la canción |
| I | **Nuestra constelación** | Une estrellas con el dedo hasta descubrir un corazón lleno de nebulosa |
| II | **Nuestro tiempo** | Contador en directo de lo que lleváis juntos y 6 planetas (uno por mes) con un recuerdo |
| III | **Lluvia de deseos** | Atrapa estrellas fugaces; cada una guarda una promesa |
| IV | **Un jardín para ti** | Planta flores bajo la luna; las luciérnagas siguen su dedo |
| V | **Las piezas de mi corazón** | Puzle: el corazón con su nombre se rompe en 6 piezas y hay que juntarlas |
| VI | **Un secreto** | Frota el polvo de estrellas para descubrir una frase escondida |
| VII | **Llena mi corazón** | Mantiene el dedo pulsado hasta llenarlo; luego fuegos artificiales |
| VIII | **Una carta para ti** | La carta se escribe sola |
| ∞ | **Nuestro universo** | El final: una galaxia en 3D cuyas estrellas son palabras de amor. Se gira con el dedo, se amplía con dos dedos y cada palabra se puede tocar. **Se queda ahí para siempre.** |

## Personalizarlo

Todo el texto está en **`contenido.txt`** (en GitHub: abre el archivo → lápiz ✏️ → cambia → *Commit changes*):

- `nombre`, `inicio` (fecha en que empezasteis), `firma`
- `mes1` … `mes6`: un recuerdo por cada mes
- `promesa1` … `promesa5`: las promesas de las estrellas fugaces
- `secreto`: la frase escondida
- `palabras`: las palabras que forman el universo (separadas por comas)
- `final`: la frase debajo de “Feliz 6 meses”
- `[carta]`: todo lo que haya debajo es la carta
- `cancion` / `titulo_cancion`: código del vídeo de YouTube, lo que va tras `youtu.be/` (vacío = sin música)
- `audio`: opcional, nombre de un archivo de audio subido junto a la página (p. ej. `cancion.mp3`); si está, se usa en lugar de YouTube
- `abrir`: opcional, la página enseña una cuenta atrás hasta ese día (para verla antes: añade `?ver` al enlace)

Para revisar un capítulo concreto: añade `?cap=5` (del 0 al 9) al final del enlace.

## Probarlo en tu ordenador

```
python -m http.server 8000
```

y abre http://localhost:8000
