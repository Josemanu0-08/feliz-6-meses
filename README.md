# 💌 Feliz 6 meses

Una experiencia interactiva por capítulos, hecha en **Python** (se ejecuta en el navegador con
[PyScript](https://pyscript.net) y se dibuja en un `<canvas>`):

| | Capítulo | Qué hace ella |
|---|---|---|
| 0 | **El sobre** | Toca el sobre: se abre, sale la tarjeta y empieza la canción |
| 1 | **Nuestra constelación** | Une estrellas con el dedo hasta descubrir un corazón en el cielo |
| 2 | **Nuestro tiempo** | Contador en directo de lo que lleváis juntos y 6 luces (una por mes) que abren un recuerdo |
| 3 | **Un jardín para ti** | Toca para plantar flores que crecen y florecen; las luciérnagas siguen su dedo |
| 4 | **Llena mi corazón** | Mantiene el dedo pulsado hasta llenarlo; luego lanza fuegos artificiales tocando el cielo |
| 5 | **La carta** | La carta se escribe sola mientras suben corazones |

## Personalizarlo

Todo el texto está en **`contenido.txt`** (en GitHub: abre el archivo → lápiz ✏️ → cambia → *Commit changes*):

- `nombre`, `inicio` (fecha en que empezasteis), `firma`
- `mes1` … `mes6`: un recuerdo por cada mes
- `[carta]`: todo lo que haya debajo es la carta final
- `cancion` / `titulo_cancion`: vídeo de YouTube (vacío = sin música)
- `abrir`: opcional, la página muestra una cuenta atrás hasta ese día (para verla antes: añade `?ver` al enlace)

Para revisar un capítulo concreto: añade `?cap=3` (del 0 al 5) al final del enlace.

## Probarlo en tu ordenador

```
python -m http.server 8000
```

y abre http://localhost:8000
