"""Catálogo de temáticas de StudioSmart y generador de prompts collage con TODAS las personas."""

from __future__ import annotations

from typing import Any

CATEGORIES: list[dict[str, str]] = [
    {"id": "todos", "label": "Todos los estilos"},
    {"id": "estudio", "label": "Estudio & Clásicos"},
    {"id": "exteriores", "label": "Aire Libre & Viajes"},
    {"id": "navidad", "label": "Navidad & Fiestas"},
    {"id": "editorial", "label": "Editorial & Gala"},
    {"id": "arte", "label": "Arte & Fantasía"},
    {"id": "retro", "label": "Retro & Divertido"},
]

# Cada tema incluye: id, name, category, description (para clientes, sin jerga técnica),
# preview (ruta a miniatura recortada), y style_brief (dirección visual interna).
THEMES: list[dict[str, Any]] = [
    # --- Screenshot 1 ---
    {
        "id": "hollywood-bn",
        "name": "Editorial de Hollywood B&N",
        "category": "editorial",
        "description": "Elegancia cinematográfica en blanco y negro con iluminación de estudio de revista.",
        "preview": "/static/assets/themes/hollywood-bn.jpg",
        "style_brief": (
            "Classic black-and-white Hollywood celebrity editorial studio photography. Deep rich blacks, "
            "luminous highlights, dramatic sculpted studio key lighting, timeless monochrome silver-gelatin tonal range, "
            "sleek dark velvet and tailored black evening attire against a seamless dark charcoal backdrop."
        ),
    },
    {
        "id": "hoja-familiar-estudio",
        "name": "Estudio Familiar Luminoso",
        "category": "estudio",
        "description": "Nuestro clásico luminoso en fondo blanco con vestuario neutro elegante y poses espontáneas.",
        "preview": "/static/assets/themes/hoja-familiar-estudio.jpg",
        "style_brief": (
            "Bright, airy, high-key contemporary family studio photography. Large diffused softboxes, soft frontal "
            "illumination, delicate shadows, seamless pure white background, coordinated casual chic outfits in ivory, "
            "cream, oatmeal, soft beige knitwear and light denim."
        ),
    },
    {
        "id": "escaleras-villa",
        "name": "Escaleras de la Villa",
        "category": "exteriores",
        "description": "Retrato sofisticado en las escaleras de piedra de una villa europea rodeada de jardines.",
        "preview": "/static/assets/themes/escaleras-villa.jpg",
        "style_brief": (
            "Mediterranean historic stone villa exterior steps surrounded by lush greenery and warm terracotta walls. "
            "Soft golden natural daylight, refined linen and cream-toned resort attire, relaxed European estate elegance."
        ),
    },
    {
        "id": "corbata-negra",
        "name": "Gala Corbata Negra",
        "category": "editorial",
        "description": "Sesión de gala formal con vestidos largos y esmoquin en salón palaciego con candelabros.",
        "preview": "/static/assets/themes/corbata-negra.jpg",
        "style_brief": (
            "Luxury grand estate ballroom and marble staircase with crystal chandeliers and gilded frames. "
            "Warm ambient chandelier glow balanced with soft editorial flash, black-tie formal attire, tailored tuxedos "
            "and floor-length silk evening gowns in black, burgundy, and emerald."
        ),
    },
    {
        "id": "estudio-alta-luminosidad",
        "name": "Alta Luminosidad Blanca",
        "category": "estudio",
        "description": "Fotografía de estudio limpia, fresca y minimalista con luz suave envolvente.",
        "preview": "/static/assets/themes/estudio-alta-luminosidad.jpg",
        "style_brief": (
            "Ultra-clean minimalist high-key studio portrait photography on a seamless bright white cyclorama. "
            "Crisp, natural skin tones, effortless joy, coordinated crisp white shirts, cream dresses, and light blue denim."
        ),
    },
    {
        "id": "banco-jardin",
        "name": "Banco de Jardín Botánico",
        "category": "exteriores",
        "description": "Ambiente romántico y fresco rodeado de flores blancas y follaje primaveral.",
        "preview": "/static/assets/themes/banco-jardin.jpg",
        "style_brief": (
            "Lush blooming English garden with a vintage white wooden garden bench surrounded by white hydrangeas and soft foliage. "
            "Soft overcast garden daylight, pastel cream, sage green, and dusty neutral linen outfits, gentle organic tones."
        ),
    },
    {
        "id": "bienvenido-ano-nuevo",
        "name": "¡Bienvenido Año Nuevo!",
        "category": "navidad",
        "description": "Celebración nocturna al aire libre con fuegos artificiales dorados y ambiente festivo.",
        "preview": "/static/assets/themes/bienvenido-ano-nuevo.jpg",
        "style_brief": (
            "Festive New Year's Eve outdoor city evening celebration with dazzling golden fireworks bursting across a twilight sky, "
            "warm bokeh city lights, cozy chic winter coats, scarves, and champagne-gold evening touches."
        ),
    },
    {
        "id": "clasico-primer-plano",
        "name": "Clásico en Primer Plano",
        "category": "estudio",
        "description": "Retratos cercanos llenos de calidez y conexión sobre fondo gris topo atemporal.",
        "preview": "/static/assets/themes/clasico-primer-plano.jpg",
        "style_brief": (
            "Timeless intimate studio portrait photography against a soft warm taupe-gray canvas backdrop. "
            "Soft Rembrandt-inspired key lighting, refined navy, black, and ivory tailored outfits, warm affectionate expressions."
        ),
    },
    # --- Screenshot 2 ---
    {
        "id": "campo-hora-dorada",
        "name": "Campo en Hora Dorada",
        "category": "exteriores",
        "description": "Luz dorada del atardecer en una pradera abierta con brisa natural y calidez mágica.",
        "preview": "/static/assets/themes/campo-hora-dorada.jpg",
        "style_brief": (
            "Sun-drenched open wildflower meadow during golden hour sunset. Warm amber backlighting creating luminous rim light, "
            "breezy white linen dresses and soft earthy casual outfits, dreamy shallow depth of field."
        ),
    },
    {
        "id": "caminata-hombro-con-hombro",
        "name": "Caminata Campestre",
        "category": "exteriores",
        "description": "Escenas naturales caminando juntos por un sendero arbolado bajo luz cálida.",
        "preview": "/static/assets/themes/caminata-hombro-con-hombro.jpg",
        "style_brief": (
            "Sunlit rustic country lane framed by lush green hedgerows and trees at late afternoon. "
            "Candid lifestyle motion, relaxed denim jeans, soft white blouses and neutral casual layers, authentic warmth."
        ),
    },
    {
        "id": "playa-hora-dorada",
        "name": "Playa al Atardecer",
        "category": "exteriores",
        "description": "Sesión costera descalzos sobre la arena con el mar brillante y luz dorada.",
        "preview": "/static/assets/themes/playa-hora-dorada.jpg",
        "style_brief": (
            "Serene sandy beach shoreline at golden hour sunset with gentle ocean waves and warm glowing horizon. "
            "Barefoot breezy coastal attire in ivory, sand, beige linen, and soft seafoam tones, sun-kissed natural photography."
        ),
    },
    {
        "id": "silueta-linterna",
        "name": "Luz Cálida Íntima",
        "category": "editorial",
        "description": "Iluminación cálida dorada sobre fondo negro profundo para retratos íntimos y modernos.",
        "preview": "/static/assets/themes/silueta-linterna.jpg",
        "style_brief": (
            "Intimate low-key chiaroscuro studio photography illuminated by a warm golden lantern-like key light against a pure "
            "velvet black background. Cozy black knitwear, glowing skin tones, sparkling warm bokeh highlights."
        ),
    },
    {
        "id": "abrazo-celestial",
        "name": "Abrazo Celestial",
        "category": "arte",
        "description": "Atmósfera etérea y luminosa entre nubes doradas con tonos blancos y crema.",
        "preview": "/static/assets/themes/abrazo-celestial.jpg",
        "style_brief": (
            "Dreamy ethereal portrait surrounded by soft glowing golden-white clouds and heavenly warm sunlit mist. "
            "All-white and ivory soft cotton and knitwear, radiant serene smiles, gentle backlit halo glow."
        ),
    },
    {
        "id": "doble-exposicion",
        "name": "Estudio Doble Exposición",
        "category": "arte",
        "description": "Composición artística de estudio que combina retratos nítidos con siluetas etéreas en blanco y negro.",
        "preview": "/static/assets/themes/doble-exposicion.jpg",
        "style_brief": (
            "Artistic fine-art double-exposure studio portrait blending crisp full-color family portraits in the foreground "
            "with soft translucent monochrome close-up silhouettes fading gracefully into a bright alabaster background."
        ),
    },
    {
        "id": "retrato-clasico-estudio",
        "name": "Retrato Clásico Atemporal",
        "category": "estudio",
        "description": "Elegancia sobria con vestuario azul marino y beige sobre telón pintado de estudio.",
        "preview": "/static/assets/themes/retrato-clasico-estudio.jpg",
        "style_brief": (
            "Classic fine-art portrait studio with a hand-painted warm beige-grey canvas backdrop and vintage wooden studio stool. "
            "Refined coordinated navy blue, crisp light blue, and cream formal-casual wardrobe, balanced soft studio lighting."
        ),
    },
    {
        "id": "selfie-familiar-calida",
        "name": "Selfie Familiar Natural",
        "category": "exteriores",
        "description": "Estilo espontáneo y cercano bañado por luz cálida natural, como el mejor recuerdo juntos.",
        "preview": "/static/assets/themes/selfie-familiar-calida.jpg",
        "style_brief": (
            "Candid warm sunlit close-together lifestyle photography styled like effortless natural handheld portraits "
            "in golden outdoor light, genuine joyful laughter, casual cozy neutral sweaters and soft sunglasses/accessories."
        ),
    },
    # --- Screenshot 3 ---
    {
        "id": "estudio-editorial-oscuro",
        "name": "Estudio Editorial Oscuro",
        "category": "editorial",
        "description": "Look de portada de revista con sofá vintage de cuero y telón texturizado oscuro.",
        "preview": "/static/assets/themes/estudio-editorial-oscuro.jpg",
        "style_brief": (
            "High-fashion editorial portrait studio with a weathered dark teal-slate hand-painted canvas backdrop and vintage "
            "cognac leather sofa. Dramatic directional studio softbox lighting, sophisticated dark tailored coats and moody earthy tones."
        ),
    },
    {
        "id": "nochevieja-dorada",
        "name": "Fiesta de Nochevieja",
        "category": "navidad",
        "description": "Brillo dorado, confeti, globos metálicos y glamour de celebración de fin de año.",
        "preview": "/static/assets/themes/nochevieja-dorada.jpg",
        "style_brief": (
            "Glamorous New Year's Eve indoor party with sparkling gold balloons, warm string lights, festive bokeh, "
            "sequin dresses and crisp navy blazers, celebratory champagne-toast energy."
        ),
    },
    {
        "id": "paseo-carreta-atardecer",
        "name": "Paseo Otoñal al Atardecer",
        "category": "exteriores",
        "description": "Escena acogedora de otoño con mantas de cuadros, heno y luz dorada de campo.",
        "preview": "/static/assets/themes/paseo-carreta-atardecer.jpg",
        "style_brief": (
            "Cozy autumn countryside hayride and golden sunset field with plaid blankets, warm rust, mustard, "
            "denim, and chunky cream knit sweaters, glowing amber sunset sky behind rolling hills."
        ),
    },
    {
        "id": "oleo-pradera-flor",
        "name": "Óleo en Pradera en Flor",
        "category": "arte",
        "description": "Retrato pictórico estilo pintura al óleo luminosa rodeado de flores silvestres.",
        "preview": "/static/assets/themes/oleo-pradera-flor.jpg",
        "style_brief": (
            "Fine-art impressionist oil-painting portrait style with visible painterly brushwork yet exact facial likeness, "
            "set in a sunlit blooming wildflower meadow with soft pastel skies and warm ivory summer clothing."
        ),
    },
    {
        "id": "gloria-garaje",
        "name": "Clásico del Garaje",
        "category": "retro",
        "description": "Estilo cinematográfico junto a un auto deportivo clásico rojo en garaje vintage.",
        "preview": "/static/assets/themes/gloria-garaje.jpg",
        "style_brief": (
            "Cinematic Americana vintage garage portrait featuring a gleaming cherry-red classic muscle car, warm workshop "
            "glow, leather jackets, denim jeans, and nostalgic rock-and-roll lifestyle energy."
        ),
    },
    {
        "id": "oleo-biblioteca-gala",
        "name": "Biblioteca de Gala",
        "category": "editorial",
        "description": "Ambiente distinguido de mansión clásica con biblioteca de madera y vestuario de etiqueta.",
        "preview": "/static/assets/themes/oleo-biblioteca-gala.jpg",
        "style_brief": (
            "Aristocratic candlelit grand manor library lined with antique leather-bound books and warm mahogany paneling. "
            "Rich golden painterly lighting, black tuxedos, emerald and jewel-toned formal evening gowns."
        ),
    },
    {
        "id": "retrato-luz-roja",
        "name": "Retrato con Luz Roja",
        "category": "editorial",
        "description": "Fotografía contemporánea vanguardista con iluminación cinematográfica carmesí.",
        "preview": "/static/assets/themes/retrato-luz-roja.jpg",
        "style_brief": (
            "Modern avant-garde editorial studio photography bathed in rich crimson-red neon rim lighting and deep warm shadows, "
            "sleek minimalist black outfits, high-fashion magazine aesthetic."
        ),
    },
    {
        "id": "generaciones-abrazan",
        "name": "Abrazo Cálido Borgoña",
        "category": "estudio",
        "description": "Retrato entrañable en tonos cálidos vino y terracota con iluminación suave clásica.",
        "preview": "/static/assets/themes/generaciones-abrazan.jpg",
        "style_brief": (
            "Warm, deeply affectionate heritage studio portrait against a rich warm brown textured canvas backdrop. "
            "Coordinated deep burgundy, maroon, and warm rust knitted sweaters, soft enveloping golden studio light."
        ),
    },
    # --- Screenshot 4 ---
    {
        "id": "espatula-bold",
        "name": "Arte Espátula Moderno",
        "category": "arte",
        "description": "Estilo galería de arte contemporáneo con pinceladas vibrantes de azul, blanco y rojo.",
        "preview": "/static/assets/themes/espatula-bold.jpg",
        "style_brief": (
            "Bold contemporary palette-knife acrylic and oil painting style with expressive textured strokes in cobalt blue, "
            "crimson, and ivory white in the background while keeping all faces razor-sharp and completely faithful."
        ),
    },
    {
        "id": "corte-tudor",
        "name": "Corte Real Histórica",
        "category": "arte",
        "description": "Retrato majestuoso de época con vestuario real bordado en oro y terciopelo.",
        "preview": "/static/assets/themes/corte-tudor.jpg",
        "style_brief": (
            "Opulent Renaissance / Tudor royal court portrait in a grand castle hall. Rich velvet and gold-embroidered "
            "royal period garments, warm Dutch-master museum lighting, dignified and playful regal poses."
        ),
    },
    {
        "id": "movimiento-velocidad",
        "name": "Convertible en la Costa",
        "category": "exteriores",
        "description": "Aventura soleada en auto descapotable rojo por una carretera panorámica junto al mar.",
        "preview": "/static/assets/themes/movimiento-velocidad.jpg",
        "style_brief": (
            "Dynamic sun-drenched coastal highway adventure in a glossy red classic convertible overlooking sparkling blue ocean cliffs. "
            "Crisp motion energy, wind-kissed smiles, stylish sunglasses and breezy summer vacation outfits."
        ),
    },
    {
        "id": "leyenda-humo",
        "name": "Estrella de Cine y Motor",
        "category": "editorial",
        "description": "Sesión cinematográfica llena de actitud con chaquetas de cuero y auto deportivo.",
        "preview": "/static/assets/themes/leyenda-humo.jpg",
        "style_brief": (
            "Dramatic cinema action-editorial photography on an atmospheric asphalt track with a sleek dark sports car, "
            "stylized dramatic mist/smoke backlit by golden sunset, cool black leather jackets and confident movie-poster lighting."
        ),
    },
    {
        "id": "pijamas-navidenos",
        "name": "Pijamas Navideños a Juego",
        "category": "navidad",
        "description": "Mañana acogedora de Navidad con pijamas de cuadros rojos, chocolate caliente y árbol iluminado.",
        "preview": "/static/assets/themes/pijamas-navidenos.jpg",
        "style_brief": (
            "Cozy Christmas morning living room in front of a glowing decorated Christmas tree and warm fireplace. "
            "Matching red-and-black tartan plaid Christmas pajamas, steaming cocoa mugs, warm twinkling fairy lights."
        ),
    },
    {
        "id": "adornos-gigantes",
        "name": "Navidad de Adornos Gigantes",
        "category": "navidad",
        "description": "Estudio festivo luminoso rodeado de esferas navideñas gigantes doradas y rojas.",
        "preview": "/static/assets/themes/adornos-gigantes.jpg",
        "style_brief": (
            "Festive upscale holiday studio set filled with oversized glossy red, gold, and champagne Christmas ornaments "
            "and snowy evergreen branches. Coordinated cream sweaters and festive velvet red accents, bright joyful glow."
        ),
    },
    {
        "id": "arbol-gran-ciudad",
        "name": "Árbol de la Gran Ciudad",
        "category": "navidad",
        "description": "Magia invernal frente a un árbol de Navidad monumental en una plaza iluminada.",
        "preview": "/static/assets/themes/arbol-gran-ciudad.jpg",
        "style_brief": (
            "Magical winter evening in front of a towering glowing metropolitan Christmas tree sparkling with thousands of golden lights. "
            "Chic camel, charcoal, and burgundy winter wool coats, knit scarves, soft falling snow glow."
        ),
    },
    {
        "id": "nochebuena-elegante",
        "name": "Gala de Nochebuena",
        "category": "navidad",
        "description": "Elegancia festiva en salón decorado con luces doradas, terciopelo rojo y regalos.",
        "preview": "/static/assets/themes/nochebuena-elegante.jpg",
        "style_brief": (
            "Sophisticated Christmas Eve celebration in an opulent parlor with a towering golden-lit tree and wrapped presents. "
            "Formal holiday attire in deep ruby velvet, forest green, cream, and tailored dark suits."
        ),
    },
    # --- Screenshot 5 ---
    {
        "id": "luces-navidad-bn",
        "name": "Luces Navideñas B&N",
        "category": "navidad",
        "description": "Retrato artístico en blanco y negro iluminado por pequeñas luces navideñas de colores.",
        "preview": "/static/assets/themes/luces-navidad-bn.jpg",
        "style_brief": (
            "Artistic selective-color black-and-white studio portrait against a dark backdrop, playfully draped with glowing "
            "multicolor Christmas string lights casting a magical soft glow on smiling faces."
        ),
    },
    {
        "id": "papel-regalo-puerta",
        "name": "Sorpresa de Papel de Regalo",
        "category": "navidad",
        "description": "Divertida sesión festiva asomándose a través de papel de regalo navideño.",
        "preview": "/static/assets/themes/papel-regalo-puerta.jpg",
        "style_brief": (
            "Playful festive holiday studio portrait bursting joyfully through torn red-and-gold Christmas wrapping paper "
            "framing a glowing Christmas tree behind. Cozy red festive sweaters, big laughs, bright crisp studio lighting."
        ),
    },
    {
        "id": "selfie-muneco-nieve",
        "name": "Aventura con Muñeco de Nieve",
        "category": "navidad",
        "description": "Escena nevada divertidísima con gorros tejidos junto a un simpático muñeco de nieve.",
        "preview": "/static/assets/themes/selfie-muneco-nieve.jpg",
        "style_brief": (
            "Joyful snowy winter forest portrait bundled up in matching burgundy-and-cream striped knit beanies, scarves, "
            "and cozy coats alongside a cheerful handmade snowman, soft falling snowflakes."
        ),
    },
    {
        "id": "terciopelo-tartan",
        "name": "Navidad Terciopelo y Tartán",
        "category": "navidad",
        "description": "Estudio clásico navideño con chimenea, árbol tradicional y vestuario de terciopelo.",
        "preview": "/static/assets/themes/terciopelo-tartan.jpg",
        "style_brief": (
            "Classic upscale Christmas hearth portrait beside a richly decorated evergreen tree and candlelit mantel. "
            "Coordinated velvet burgundy, cream cable-knit, and festive Scottish tartan attire, warm rich tones."
        ),
    },
    {
        "id": "selfie-papa-noel",
        "name": "Encuentro con Papá Noel",
        "category": "navidad",
        "description": "Recuerdo entrañable y alegre compartiendo sonrisas junto a Papá Noel.",
        "preview": "/static/assets/themes/selfie-papa-noel.jpg",
        "style_brief": (
            "Heartwarming joyful Christmas portrait gathered warmly with a jolly traditional Santa Claus in front of a sparkling "
            "holiday tree, festive sweaters and pajamas, glowing golden lights."
        ),
    },
    {
        "id": "trineo-renos",
        "name": "Trineo Mágico con Renos",
        "category": "navidad",
        "description": "Paseo de cuento invernal en trineo iluminado con renos bajo un bosque nevado.",
        "preview": "/static/assets/themes/trineo-renos.jpg",
        "style_brief": (
            "Magical winter fairytale sleigh ride in a snowy evergreen forest at twilight, seated together in an ornate vintage "
            "wooden sleigh pulled by reindeer with warm glowing lanterns and cozy tartan blankets."
        ),
    },
    {
        "id": "angeles-nieve",
        "name": "Ángeles de Nieve",
        "category": "navidad",
        "description": "Divertidas tomas desde arriba jugando juntos sobre la nieve fresca.",
        "preview": "/static/assets/themes/angeles-nieve.jpg",
        "style_brief": (
            "Playful overhead aerial winter photography lying together making snow angels in crisp freshly fallen white snow, "
            "wearing coordinated red, navy, and cream knitted winter sweaters and pom-pom beanies, bright joyful smiles."
        ),
    },
    {
        "id": "flash-fiesta-navidad",
        "name": "Flash de Fiesta Navideña",
        "category": "navidad",
        "description": "Estilo fotografía espontánea de fiesta con tazas festivas y árbol navideño brillante.",
        "preview": "/static/assets/themes/flash-fiesta-navidad.jpg",
        "style_brief": (
            "Trendy candid direct-flash Christmas house party photography with a glowing decorated tree behind, "
            "festive red holiday sweaters and dresses, warm mugs, lively authentic holiday energy."
        ),
    },
    # --- Screenshot 6 ---
    {
        "id": "desenfoque-luces-navidad",
        "name": "Magia de Luces Doradas",
        "category": "navidad",
        "description": "Retratos invernales rodeados de un remolino luminoso de luces navideñas doradas.",
        "preview": "/static/assets/themes/desenfoque-luces-navidad.jpg",
        "style_brief": (
            "Magical holiday portrait surrounded by swirling golden Christmas light trails and warm bokeh glow while all faces "
            "remain razor-sharp and crisp. Elegant dark winter coats and burgundy scarves."
        ),
    },
    {
        "id": "casa-luces-navidad",
        "name": "Casa de Luces Navideñas",
        "category": "navidad",
        "description": "Divertida sesión con suéteres navideños coloridos frente a una casa iluminada.",
        "preview": "/static/assets/themes/casa-luces-navidad.jpg",
        "style_brief": (
            "Fun festive Christmas portrait in front of an extravagantly illuminated holiday house covered in thousands of twinkling "
            "colorful lights, wearing playful matching colorful knit Christmas sweaters, cheerful joyful poses."
        ),
    },
    {
        "id": "navidad-rosa",
        "name": "Navidad Rosa Pastel",
        "category": "navidad",
        "description": "Decoración navideña moderna en tonos rosa suave, crema y blanco nevado.",
        "preview": "/static/assets/themes/navidad-rosa.jpg",
        "style_brief": (
            "Chic pastel pink-and-cream winter wonderland studio with flocked white-and-blush Christmas trees, soft pink gift boxes, "
            "and cozy blush, ivory, and rose knitwear, airy luminous studio lighting."
        ),
    },
    {
        "id": "robo-saco-papa-noel",
        "name": "Travesura de Regalos",
        "category": "navidad",
        "description": "Escena navideña de cuento cargando el saco gigante de regalos en una calle nevada.",
        "preview": "/static/assets/themes/robo-saco-papa-noel.jpg",
        "style_brief": (
            "Whimsical storybook Christmas village street at twilight with glowing warm shop windows, gently falling snow, "
            "playfully carrying oversized red velvet gift sacks and wrapped presents in cozy festive knitwear."
        ),
    },
    {
        "id": "senor-senora-claus",
        "name": "Clásico Rojo Navidad",
        "category": "navidad",
        "description": "Trajes festivos de terciopelo rojo con ribete blanco en un taller navideño luminoso.",
        "preview": "/static/assets/themes/senor-senora-claus.jpg",
        "style_brief": (
            "Festive luxury red velvet Santa-inspired holiday outfits trimmed with plush white faux fur, "
            "set in a warmly glowing snowy Christmas village studio with sparkling evergreen trees."
        ),
    },
    {
        "id": "bastones-caramelo",
        "name": "Estudio Bastones de Caramelo",
        "category": "navidad",
        "description": "Escenario divertido blanco y rojo decorado con bastones de caramelo gigantes.",
        "preview": "/static/assets/themes/bastones-caramelo.jpg",
        "style_brief": (
            "Bright, cheerful candy-cane holiday studio set with giant red-and-white peppermint swirls and snowy white backdrops. "
            "Coordinated bright crimson red and crisp white outfits, playful studio lighting."
        ),
    },
    {
        "id": "constructores-jengibre",
        "name": "Casa de Pan de Jengibre",
        "category": "navidad",
        "description": "Fantasía dulce navideña decorando una casa gigante de pan de jengibre y caramelos.",
        "preview": "/static/assets/themes/constructores-jengibre.jpg",
        "style_brief": (
            "Enchanting whimsical Christmas storybook scene decorating a giant life-sized gingerbread house covered in icing "
            "and colorful candies, cozy cream and festive knitwear, warm golden fairy-light glow."
        ),
    },
    {
        "id": "triptico-nieve",
        "name": "Invierno en la Nieve",
        "category": "navidad",
        "description": "Sesión invernal elegante en bosque nevado con abrigos camel, blanco y beige.",
        "preview": "/static/assets/themes/triptico-nieve.jpg",
        "style_brief": (
            "Refined snowy winter wonderland portrait in a softly frosted pine park with gentle falling snow. "
            "Coordinated camel wool coats, ivory sweaters, and beige winter accessories, crisp bright winter daylight."
        ),
    },
    # --- Screenshot 7 ---
    {
        "id": "selfie-espejo",
        "name": "Selfie en Espejo de Estudio",
        "category": "retro",
        "description": "Look moderno y relajado estilo vestidor luminoso con poses espontáneas frente al espejo.",
        "preview": "/static/assets/themes/selfie-espejo.jpg",
        "style_brief": (
            "Chic modern lifestyle mirror-portrait aesthetic inside a bright, minimalist luxury studio dressing room "
            "with warm wood trim, natural daylight, relaxed white sweaters and light denim, joyful candid poses."
        ),
    },
    {
        "id": "cajas-navidenas",
        "name": "Cajas Festivas de Navidad",
        "category": "navidad",
        "description": "Retrato creativo con iluminación dorada cálida y ambiente acogedor festivo.",
        "preview": "/static/assets/themes/cajas-navidenas.jpg",
        "style_brief": (
            "Playful cozy Christmas portrait inside warm wooden holiday frames glowing with golden fairy lights, "
            "holiday sweaters, cocoa mugs, gift ribbons, and bright cheerful expressions."
        ),
    },
    {
        "id": "corazon-flores",
        "name": "Arco Corazón de Flores",
        "category": "exteriores",
        "description": "Escenario romántico al aire libre enmarcado por un arco floral rojo y blanco.",
        "preview": "/static/assets/themes/corazon-flores.jpg",
        "style_brief": (
            "Romantic sunlit garden portrait framed by a lush giant heart-shaped arch of fresh red and white roses. "
            "Soft dreamy bokeh garden background, crisp white and pastel summer elegance."
        ),
    },
    {
        "id": "paparazzi-urbano",
        "name": "Estilo Paparazzi Urbano",
        "category": "editorial",
        "description": "Moda callejera elegante caminando por una avenida cosmopolita como celebridades.",
        "preview": "/static/assets/themes/paparazzi-urbano.jpg",
        "style_brief": (
            "Chic celebrity street-style paparazzi photography walking together down a stylish European or New York avenue. "
            "Tailored camel and charcoal trench coats, stylish sunglasses, takeaway coffee cups, crisp candid telephoto lens look."
        ),
    },
    {
        "id": "cadena-polaroid",
        "name": "Recuerdos Polaroid",
        "category": "retro",
        "description": "Ambiente cálido íntimo con guirnalda de luces y fotos instantáneas colgadas.",
        "preview": "/static/assets/themes/cadena-polaroid.jpg",
        "style_brief": (
            "Warm nostalgic cozy indoor portrait with glowing golden fairy lights and hanging vintage instant-photo garland "
            "softly blurred in the background, cozy cream and earth-toned knit sweaters, warm analog film grain."
        ),
    },
    {
        "id": "estudio-retro-mall",
        "name": "Estudio Retro Años 90",
        "category": "retro",
        "description": "Nostalgia auténtica de los estudios clásicos de los 90 con telón azul moteado.",
        "preview": "/static/assets/themes/estudio-retro-mall.jpg",
        "style_brief": (
            "Authentic nostalgic 1990s portrait studio with a classic mottled blue-slate muslin backdrop, soft vintage studio flash, "
            "subtle Kodak film color palette, charming retro denim, floral and corduroy smart-casual outfits."
        ),
    },
    {
        "id": "portada-crosswalk",
        "name": "Cruce Peatonal Icónico",
        "category": "exteriores",
        "description": "Sesión urbana icónica cruzando una avenida histórica europea con estilo editorial.",
        "preview": "/static/assets/themes/portada-crosswalk.jpg",
        "style_brief": (
            "Iconic editorial street photography walking together across a classic European city crosswalk with grand historic "
            "architecture in the background. Coordinated camel, navy, and cream tailored city coats, crisp daylight."
        ),
    },
    {
        "id": "tintype-reliquia",
        "name": "Reliquia Vintage Siglo XIX",
        "category": "retro",
        "description": "Estética de fotografía antigua en sepia/plata tipo placa de época con gran carácter.",
        "preview": "/static/assets/themes/tintype-reliquia.jpg",
        "style_brief": (
            "Authentic antique 19th-century wet-plate collodion tintype photograph aesthetic in rich silver-sepia monochrome, "
            "subtle vintage vignette and fine texture, classic Victorian formal attire, solemn yet charming heirloom character."
        ),
    },
    # --- Screenshot 8 ---
    {
        "id": "callejero-angulo-bajo",
        "name": "Urbano de Ángulo Bajo",
        "category": "exteriores",
        "description": "Fotografía dinámica al aire libre con cielo azul brillante y look moderno deportivo.",
        "preview": "/static/assets/themes/callejero-angulo-bajo.jpg",
        "style_brief": (
            "Energetic modern low-angle wide-lens urban street photography against a bright blue sky with soft clouds and city skyline. "
            "Trendy neutral streetwear, olive, cream, and crisp white sneakers, sun-drenched vibrant lifestyle feel."
        ),
    },
    {
        "id": "pintura-navidad-vintage",
        "name": "Postal Navideña Vintage",
        "category": "navidad",
        "description": "Estilo ilustración clásica navideña de los años 50 junto a la chimenea y regalos.",
        "preview": "/static/assets/themes/pintura-navidad-vintage.jpg",
        "style_brief": (
            "Nostalgic mid-century vintage holiday magazine cover painting aesthetic beside a glowing fireplace, rich decorated tree, "
            "and piles of ribbon-tied presents. Warm nostalgic golden hues while preserving exact real facial likeness."
        ),
    },
    {
        "id": "cabina-fotos",
        "name": "Cabina de Fotos Clásica",
        "category": "retro",
        "description": "Estilo divertido y espontáneo de cabina fotográfica con expresiones alegres y fondo limpio.",
        "preview": "/static/assets/themes/cabina-fotos.jpg",
        "style_brief": (
            "Playful classic photo-booth studio photography with crisp bright front flash against a clean neutral curtain backdrop, "
            "spontaneous goofy smiles, hugs, peace signs, and authentic casual everyday outfits."
        ),
    },
    {
        "id": "anuario-formal",
        "name": "Anuario Clásico Formal",
        "category": "estudio",
        "description": "Retrato formal tradicional con fondo azul profundo y iluminación impecable de estudio.",
        "preview": "/static/assets/themes/anuario-formal.jpg",
        "style_brief": (
            "Polished traditional formal studio portrait against a rich navy-blue draped velvet backdrop. "
            "Crisp classic blazers, white dress shirts, velvet navy and tweed attire, timeless symmetrical studio lighting."
        ),
    },
    {
        "id": "campo-calabazas",
        "name": "Campo de Calabazas",
        "category": "exteriores",
        "description": "Colores cálidos de otoño entre calabazas doradas y árboles frondosos al atardecer.",
        "preview": "/static/assets/themes/campo-calabazas.jpg",
        "style_brief": (
            "Vibrant autumn pumpkin patch surrounded by golden-orange pumpkins and fiery fall foliage at golden hour. "
            "Cozy terracotta, cream, and mustard knitted sweaters, warm joyful seasonal daylight."
        ),
    },
    {
        "id": "apres-ski-europeo",
        "name": "Après-Ski en los Alpes",
        "category": "exteriores",
        "description": "Escapada alpina de lujo frente a montañas nevadas con bebidas calientes y ropa de invierno.",
        "preview": "/static/assets/themes/apres-ski-europeo.jpg",
        "style_brief": (
            "Luxury European Alps ski chalet terrace with dramatic snow-capped alpine peaks behind. "
            "Chic puffer jackets, shearling collars, knit beanies, steaming mugs of hot chocolate, crisp alpine sunshine."
        ),
    },
    {
        "id": "poster-copo-nieve",
        "name": "Fantasía de Invierno",
        "category": "arte",
        "description": "Composición mágica invernal entre copos de nieve brillantes y bosque encantado.",
        "preview": "/static/assets/themes/poster-copo-nieve.jpg",
        "style_brief": (
            "Enchanting cinematic winter wonderland portrait framed by shimmering falling snowflakes, snowy white pines, "
            "and soft twilight blue-and-silver glow, coordinated crisp white and cream cozy winter knitwear."
        ),
    },
    {
        "id": "tren-nocturno-navidad",
        "name": "Tren Nocturno de Navidad",
        "category": "navidad",
        "description": "Viaje mágico en vagón de madera antiguo con ventanas nevadas y chocolate caliente.",
        "preview": "/static/assets/themes/tren-nocturno-navidad.jpg",
        "style_brief": (
            "Magical Polar-Express inspired vintage wooden train carriage at night with frosted snowy windows glowing softly, "
            "warm brass lamps, cozy red-and-cream tartan sweaters and steaming cocoa mugs."
        ),
    },
    # --- Screenshot 9 ---
    {
        "id": "figuras-accion",
        "name": "Colección de Figuras",
        "category": "arte",
        "description": "Diseño creativo divertido estilo figuras coleccionables con accesorios personalizados.",
        "preview": "/static/assets/themes/figuras-accion.jpg",
        "style_brief": (
            "Playful creative collector's showcase aesthetic styled as ultra-detailed lifelike collectible portraits inside "
            "a sleek glossy cobalt-blue and gold display box with fun mini lifestyle accessories, keeping real recognizable faces."
        ),
    },
    {
        "id": "gotica-velas",
        "name": "Salón a la Luz de las Velas",
        "category": "editorial",
        "description": "Atmósfera misteriosa y sofisticada iluminada por decenas de velas en salón antiguo.",
        "preview": "/static/assets/themes/gotica-velas.jpg",
        "style_brief": (
            "Atmospheric candlelit historic Gothic manor library filled with hundreds of warm flickering tall candles. "
            "Rich dark burgundy velvet and tailored black formal attire, dramatic cinematic warm chiaroscuro lighting."
        ),
    },
    {
        "id": "dia-foto-escolar",
        "name": "Estudio Clásico Escolar",
        "category": "retro",
        "description": "Retratos clásicos limpios con telón azul-gris moteado y estilo simpático tradicional.",
        "preview": "/static/assets/themes/dia-foto-escolar.jpg",
        "style_brief": (
            "Classic crisp portrait studio with traditional mottled steel-blue and slate studio backdrops, "
            "neat collared shirts, sweaters, and timeless bright school-portrait studio lighting with warm natural smiles."
        ),
    },
    {
        "id": "polaroid-88",
        "name": "Instantánea Analógica 88",
        "category": "retro",
        "description": "Tonos cálidos analógicos con textura de película instantánea y nostalgia genuina.",
        "preview": "/static/assets/themes/polaroid-88.jpg",
        "style_brief": (
            "Authentic late-1980s vintage instant analog film photography aesthetic with warm pastel tones, gentle flash falloff, "
            "cozy retro living room setting, vintage patterned knitwear, candid nostalgic warmth."
        ),
    },
    {
        "id": "estudio-retro-87",
        "name": "Retrato Retro 1987",
        "category": "retro",
        "description": "Estudio vintage ochentero con colores ricos y estilo elegante clásico.",
        "preview": "/static/assets/themes/estudio-retro-87.jpg",
        "style_brief": (
            "Classic 1987 portrait studio photography on a rich mottled ocean-blue canvas backdrop with warm vintage strobe lighting, "
            "classic tailored corduroy blazers, jewel-toned blouses, and charming retro studio styling."
        ),
    },
    {
        "id": "januca-kodachrome",
        "name": "Celebración Kodachrome",
        "category": "navidad",
        "description": "Velas cálidas de celebración familiar con tonos cinematográficos clásicos de película.",
        "preview": "/static/assets/themes/januca-kodachrome.jpg",
        "style_brief": (
            "Warm nostalgic Kodachrome film celebration in an intimate dining room glowing with golden candlelight and a festive menorah "
            "on the mantel. Coordinated navy, cream, and knitted winter sweaters, rich classic film colors."
        ),
    },
    {
        "id": "pantalla-gigante",
        "name": "Estrellas en Pantalla Gigante",
        "category": "editorial",
        "description": "Momento inolvidable apareciendo juntos en la pantalla gigante de un gran concierto.",
        "preview": "/static/assets/themes/pantalla-gigante.jpg",
        "style_brief": (
            "Exciting stadium concert jumbotron moment with glowing golden crowd lights cheering below and the group smiling "
            "joyfully in bright crisp spotlight, celebratory VIP energy, chic casual evening attire."
        ),
    },
    {
        "id": "resplandor-diwali",
        "name": "Festival de Luces Doradas",
        "category": "navidad",
        "description": "Celebración luminosa rodeada de velas, flores y destellos dorados cálidos.",
        "preview": "/static/assets/themes/resplandor-diwali.jpg",
        "style_brief": (
            "Radiant festive Festival of Lights evening surrounded by glowing golden diyas, marigold garlands, and warm twinkling "
            "fairy lights. Rich embroidered jewel-toned burgundy, navy, and gold festive attire, warm luminous photography."
        ),
    },
    # --- Screenshot 10 ---
    {
        "id": "pose-elegante",
        "name": "Salón Clásico Elegante",
        "category": "estudio",
        "description": "Retrato distinguido en salón luminoso con madera cálida, ventanales y ropa elegante.",
        "preview": "/static/assets/themes/pose-elegante.jpg",
        "style_brief": (
            "Refined upscale portrait inside a sunlit wood-paneled classic study with tall French windows and antique armchair. "
            "Tailored navy suits, ivory dresses, warm natural window light, timeless editorial sophistication."
        ),
    },
    {
        "id": "clasico-estudio-gris",
        "name": "Estudio Minimalista Gris",
        "category": "estudio",
        "description": "Estética pulcra y moderna sobre fondo gris perla con iluminación profesional suave.",
        "preview": "/static/assets/themes/clasico-estudio-gris.jpg",
        "style_brief": (
            "Clean modern commercial studio photography against a smooth soft dove-gray seamless backdrop. "
            "Balanced editorial lighting, tailored navy, forest green, and crisp white smart-casual outfits."
        ),
    },
    {
        "id": "bn-atemporal",
        "name": "Blanco y Negro Atemporal",
        "category": "estudio",
        "description": "Fotografía monocromática sobria de alto impacto para enmarcar y conservar siempre.",
        "preview": "/static/assets/themes/bn-atemporal.jpg",
        "style_brief": (
            "Timeless fine-art black-and-white full-studio portrait on a dark matte charcoal backdrop. "
            "Sculpted classic studio lighting, tailored black and crisp white wardrobe, pure emotional connection."
        ),
    },
    {
        "id": "clasico-luminoso-azul",
        "name": "Estudio Fresco Azul Cielo",
        "category": "estudio",
        "description": "Fondo azul cielo suave y luminoso con vestuario fresco en blanco y azul marino.",
        "preview": "/static/assets/themes/clasico-luminoso-azul.jpg",
        "style_brief": (
            "Bright, fresh contemporary studio photography on a soft powdery sky-blue backdrop. "
            "Coordinated crisp white, cobalt, and navy smart-casual attire, luminous airy lighting, upbeat warm smiles."
        ),
    },
    {
        "id": "clasico-calido-beige",
        "name": "Estudio Cálido Beige",
        "category": "estudio",
        "description": "Tonos crema y arena envolventes con iluminación suave natural de estudio.",
        "preview": "/static/assets/themes/clasico-calido-beige.jpg",
        "style_brief": (
            "Warm inviting studio portrait against a soft sand-beige backdrop with a classic wooden bench. "
            "Coordinated navy, ivory, and soft cream outfits, gentle flattering golden-white studio lighting."
        ),
    },
    {
        "id": "luz-natural-hogar",
        "name": "Luz Natural en Casa",
        "category": "estudio",
        "description": "Sesión lifestyle luminosa junto a grandes ventanales con estética relajada y moderna.",
        "preview": "/static/assets/themes/luz-natural-hogar.jpg",
        "style_brief": (
            "Airy modern home lifestyle photography beside tall sunlit white-framed windows and warm hardwood floors. "
            "Effortless casual white, soft blue, and beige outfits, pure natural window light and relaxed joy."
        ),
    },
    {
        "id": "amor-apilado-bn",
        "name": "Abrazos en Blanco y Negro",
        "category": "estudio",
        "description": "Retratos cercanos llenos de ternura y risas en blanco y negro luminoso.",
        "preview": "/static/assets/themes/amor-apilado-bn.jpg",
        "style_brief": (
            "Warm joyful high-contrast black-and-white studio photography focusing on affectionate piled-in hugs, "
            "cheek-to-cheek closeness, radiant genuine laughter, soft luminous lighting, casual light tops."
        ),
    },
    {
        "id": "estilo-herencia",
        "name": "Estilo Herencia Clásica",
        "category": "estudio",
        "description": "Retrato señorial junto a chimenea de piedra y paneles de madera en mansión clásica.",
        "preview": "/static/assets/themes/estilo-herencia.jpg",
        "style_brief": (
            "Distinguished heirloom estate portrait in a refined historic parlor with marble fireplace, dark oak paneling, "
            "and antique gilded accents. Tailored navy, cream, and tweed classic attire, rich warm editorial lighting."
        ),
    },
]

THEMES_BY_ID: dict[str, dict[str, Any]] = {t["id"]: t for t in THEMES}
DEFAULT_THEME_ID = "hoja-familiar-estudio"


def get_public_themes() -> list[dict[str, str]]:
    """Devuelve temáticas seguras para mostrar al cliente (sin exponer prompts internos)."""
    return [
        {
            "id": t["id"],
            "name": t["name"],
            "category": t["category"],
            "description": t["description"],
            "preview": f"{t['preview']}?v=hd1",
        }
        for t in THEMES
    ]


def build_collage_prompt(theme_id: str, num_people: int) -> tuple[dict[str, Any], str]:
    """
    Construye el prompt maestro de hoja de contacto de 6 cuadros para la temática elegida,
    garantizando estrictamente que TODAS las personas subidas aparezcan en CADA uno de los 6 cuadros.
    """
    theme = THEMES_BY_ID.get(theme_id) or THEMES_BY_ID[DEFAULT_THEME_ID]
    n = max(1, int(num_people))

    if n == 1:
        group_rule = (
            "The reference image shows 1 person. This exact person MUST appear clearly in ALL 6 photographic frames "
            "with exact facial identity preserved across every single frame."
        )
        frame_poses = (
            "- Frame 1: Warm intimate close-up portrait smiling naturally toward the camera.\n"
            "- Frame 2: Relaxed medium portrait from the waist up with natural hand posture.\n"
            "- Frame 3: Full-body standing portrait showing complete outfit and natural stance.\n"
            "- Frame 4: Candid laughing lifestyle shot looking slightly off-camera.\n"
            "- Frame 5: Seated or leaning relaxed editorial pose.\n"
            "- Frame 6: Dynamic, joyful medium-wide lifestyle pose fitting the theme."
        )
    else:
        group_rule = (
            f"MANDATORY COMPLETE GROUP RULE — EXACTLY {n} PEOPLE IN EVERY SINGLE FRAME:\n"
            f"The uploaded reference photographs show {n} distinct people. "
            f"ALL {n} PEOPLE MUST APPEAR TOGETHER IN EVERY SINGLE ONE OF THE 6 PHOTOGRAPHIC FRAMES "
            f"(Frame 1 must have all {n} people, Frame 2 must have all {n} people, Frame 3 must have all {n} people, "
            f"Frame 4 must have all {n} people, Frame 5 must have all {n} people, and Frame 6 must have all {n} people).\n"
            f"- STRICTLY FORBIDDEN: DO NOT create solo portraits, pairs, trios, or partial subsets of fewer than {n} people in ANY frame.\n"
            f"- STRICTLY FORBIDDEN: NEVER omit, crop out, hide behind someone, or duplicate any of the {n} people.\n"
            f"- Every single one of the {n} faces must be clearly visible, unobscured, well-lit, and accurately recognizable in ALL 6 frames."
        )
        frame_poses = (
            f"- Frame 1 (Top-Left): Tight affectionate group huddle close-up with ALL {n} people bringing their heads close together smiling warmly at the camera.\n"
            f"- Frame 2 (Top-Center): Medium group embrace portrait with ALL {n} people standing close with arms around each other.\n"
            f"- Frame 3 (Top-Right): Full-body standing group portrait showing ALL {n} people together side by side in natural relaxed postures.\n"
            f"- Frame 4 (Bottom-Left): Candid spontaneous laughing moment with ALL {n} people interacting affectionately and sharing genuine joy.\n"
            f"- Frame 5 (Bottom-Center): Layered or seated group composition with ALL {n} people arranged harmoniously at slightly different heights.\n"
            f"- Frame 6 (Bottom-Right): Playful dynamic full-group lifestyle pose with ALL {n} people together celebrating the scene."
        )

    prompt = f"""Create a premium professional photography contact sheet consisting of 6 DIFFERENT full-group photographs arranged together in ONE SINGLE IMAGE.

**LAYOUT AND STRUCTURE:**
Create a clean, elegant editorial photo collage with exactly 6 distinct photographic frames arranged in a tidy grid (3 columns × 2 rows for landscape, or 2 columns × 3 rows for vertical). Separate all 6 photographs with thin, crisp white gutters. Every frame must be a complete, independent professional photograph with a genuinely different pose, camera angle, framing, and interaction.

**{group_rule}**

**THEME, SETTING, LIGHTING AND WARDROBE ({theme['name']}):**
{theme['style_brief']}

**FRAME-BY-FRAME POSE VARIATIONS (EVERY FRAME INCLUDES ALL {n} PEOPLE):**
{frame_poses}
Adapt every pose naturally to the exact ages, heights, and physical characteristics of the {n} people from the reference photographs.

**ANATOMICAL AND IDENTITY ACCURACY:**
Preserve the exact facial identity of EVERY person from the uploaded reference photographs. Do not alter, regenerate, beautify, age-shift, swap, or blend facial features between people. Maintain 100% consistent facial identity for each individual across ALL 6 frames.
Generate realistic bodies with anatomically accurate proportions, natural posture, shoulders, arms, hands, and five-fingered hands consistent with each person's apparent age and physical build in the references.

**SESSION CONSISTENCY:**
All 6 photographs must look as though they were captured during the same professional photography session, sharing identical lighting quality, theme environment, coordinated wardrobe, and color grading.

**FINAL QUALITY:**
Ultra-realistic professional DSLR photography, natural skin texture, crisp eyes, authentic expressions, commercial retouching, and high visual fidelity.

IMPORTANT: The output MUST be ONE SINGLE IMAGE containing 6 distinct photographs arranged in a clean white-gutter grid, with ALL {n} people clearly present in EVERY frame. No text, no captions, no watermarks, no logos, and no decorative graphics."""

    return theme, prompt
