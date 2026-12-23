/* The landing page's anvil, and the link between its model and client.
 *
 * A fragment shader draws the anvil and the heat from the last few strikes. The code
 * engraved on it is a split-flap board: each strike turns over the letters it
 * reaches, and a full blow turns the Smithy model into Python, or back. A second
 * canvas draws the sparks. Positions on the anvil are in units of 1/100 of its
 * width, from its top left corner.
 *
 * The theme runs this again whenever it swaps the page in, so nothing here is
 * global, and each run stops once its page is gone. */
(() => {
  const home = document.querySelector(".home");
  if (!home) return;

  const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  // Whether the reader has paused what moves by itself.
  let paused = localStorage.getItem("home-paused") === "true";

  const VERTEX_SHADER = `
    attribute vec2 corner;
    void main() { gl_Position = vec4(corner, 0., 1.); }`;

  const FRAGMENT_SHADER = `
    precision highp float;
    uniform vec2 size;         // Of the canvas, in CSS pixels.
    uniform float density;     // Device pixels per CSS pixel.
    uniform float time;
    uniform vec3 anvil;        // x, y, pixels per unit.
    uniform bool light;        // Whether the page is light.
    uniform vec3 mark;         // The middle of where the hammer lands on the face, how
                               // far it reaches to each side, and its heat.
    uniform vec4 strikes[8];   // x, y, age, force.
    uniform vec3 lamp;         // x, y, brightness.
    uniform float breath;      // The slow pulse of the coals, from 0 to 1.
    uniform vec4 focus;        // Where the anvil comes into focus: from and to, across
                               // and then down, in pixels.
    uniform float quietAmount; // How much it fades where it's out of focus.
    const float BLUR = 6.;     // In pixels.
    uniform sampler2D letters; // Every letter, one per tile.
    uniform vec2 tiles;        // Columns and rows of tiles.
    uniform sampler2D board;   // Per cell: the letter leaving, the letter arriving,
                               // how far it has turned, and its glow.
    uniform vec2 grid;         // Columns and rows of cells.
    uniform vec2 cell;         // The size of a cell, in units.
    uniform sampler2D drift;   // Per line: how far it has moved, in cells, as a whole number
                               // and two bytes of fraction.

    const vec3 DARK = vec3(.0275, .0235, .0235);
    const vec3 PAPER = vec3(.976, .961, .941);
    const vec3 RED = vec3(.95, .13, .085);
    const vec3 EMBER = vec3(1., .20, .07);
    const float HEIGHT = 51.82;

    // One edge of a polygon's signed distance, after Inigo Quilez.
    float edge(vec2 p, vec2 a, vec2 b, inout float side) {
      vec2 e = b - a, w = p - a;
      vec2 q = w - e * clamp(dot(w, e) / dot(e, e), 0., 1.);
      bvec3 c = bvec3(p.y >= a.y, p.y < b.y, e.x * w.y > e.y * w.x);
      if (all(c) || all(not(c))) side = -side;
      return dot(q, q);
    }

    // Distance to the outline in assets/smithy-anvil.svg. Negative inside.
    float outline(vec2 p) {
      float side = 1., d = 1e9;
      d = min(d, edge(p, vec2(82., HEIGHT), vec2(16.3, HEIGHT), side));
      d = min(d, edge(p, vec2(16.3, HEIGHT), vec2(16.3, 44.29), side));
      d = min(d, edge(p, vec2(16.3, 44.29), vec2(35.53, 35.3), side));
      d = min(d, edge(p, vec2(35.53, 35.3), vec2(35.53, 28.86), side));
      d = min(d, edge(p, vec2(35.53, 28.86), vec2(0., 11.8), side));
      d = min(d, edge(p, vec2(0., 11.8), vec2(0.), side));
      d = min(d, edge(p, vec2(0.), vec2(69.03, 0.), side));
      d = min(d, edge(p, vec2(69.03, 0.), vec2(69.03, 35.29), side));
      d = min(d, edge(p, vec2(69.03, 35.29), vec2(82., HEIGHT), side));
      float body = side * sqrt(d);

      side = 1.;
      d = 1e9;
      d = min(d, edge(p, vec2(100., 4.08), vec2(75.55, 4.08), side));
      d = min(d, edge(p, vec2(75.55, 4.08), vec2(75.55, 28.85), side));
      d = min(d, edge(p, vec2(75.55, 28.85), vec2(100., 4.08), side));
      return min(body, side * sqrt(d));
    }

    // Cold metal through red and orange to white.
    vec3 glow(float heat) {
      vec3 c = mix(vec3(.50, .46, .43), vec3(.62, .10, .06), smoothstep(0., .16, heat));
      c = mix(c, vec3(1., .27, .08), smoothstep(.12, .42, heat));
      c = mix(c, vec3(1., .66, .30), smoothstep(.4, .8, heat));
      return mix(c, vec3(1., .95, .86), smoothstep(.8, 1.4, heat));
    }

    float random(vec2 p) {
      return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
    }

    float letter(float index, vec2 at) {
      vec2 tile = vec2(mod(index, tiles.x), floor(index / tiles.x));
      return texture2D(letters, (tile + clamp(at, .02, .98)) / tiles).a;
    }

    // What a cell shows at a point: its letter, the light on its moving flap, and
    // the shadow that flap casts.
    vec3 flap(vec4 state, vec2 at) {
      float from = floor(state.r * 255. + .5), to = floor(state.g * 255. + .5), turned = state.b;
      if (turned <= 0.) return vec3(letter(from, at), 0., 1.);
      float height = max(abs(cos(turned * 3.14159265)), .001);
      if (at.y < .5) {
        // The old letter's top half falls away from the new one behind it.
        float y = .5 - (.5 - at.y) / height;
        if (turned < .5 && y >= 0.) return vec3(letter(from, vec2(at.x, y)), 1. - height * .5, 1.);
        return vec3(letter(to, at), 0., .45 + .55 * turned);
      }
      // The new letter's bottom half lands on the old one.
      float y = .5 + (at.y - .5) / height;
      if (turned >= .5 && y <= 1.) return vec3(letter(to, vec2(at.x, y)), 1. - height * .6, 1.);
      return vec3(letter(from, at), 0., 1. - .5 * turned);
    }

    // The cell at a point, and where in it, as its line moves.
    vec2 onLine(vec2 p) {
      vec2 c = p / cell;
      vec3 moved = texture2D(drift, vec2(.5, (floor(c.y) + .5) / grid.y)).rgb * 255.;
      return vec2(mod(c.x - dot(moved, vec3(1., 1. / 256., 1. / 65536.)), grid.x), c.y);
    }

    // A ring of the given width, at a distance from its middle.
    float ring(float distance, float width) {
      return exp(-distance * distance / (2. * width * width));
    }

    void main() {
      vec2 pixel = vec2(gl_FragCoord.x, size.y * density - gl_FragCoord.y) / density;
      vec2 at = (pixel - anvil.xy) / anvil.z;
      float unit = 1. / anvil.z;

      float heat = 0., flash = 0., air = 0.;
      vec2 bend = vec2(0.);
      for (int i = 0; i < 8; i++) {
        vec4 s = strikes[i];
        if (s.w <= 0.) continue;
        float r = length(at - s.xy), age = s.z, force = s.w;
        float full = smoothstep(.6, 1.4, force);
        float front = min(age, 4.) * (60. - min(age, 4.) * 7.5);

        // Every blow heats the metal near it, more than the shock wave does.
        heat += min(force, 1.2) * 1.25 * exp(-age * 2.2) * ring(r, 5. + age * 4.5);

        // The shock wave. Light taps fade nearby. Full blows cross the anvil, ring
        // behind the front, and come back off the base.
        float q = r - front, width = 1.7 + age * (2.2 + full * 1.6);
        float wave = force * exp(-r / (13. + 130. * full)) * exp(-age * (2. - 1.05 * full));
        heat += wave * (.55 + .42 * full) * ring(q, width);
        heat += wave * full * (.34 * ring(q + 13., width) + .20 * ring(q + 25., width));
        float echo = length(at - vec2(s.x, 2. * HEIGHT - s.y)) - front;
        heat += force * full * .34 * exp(-age * 1.05) * ring(echo, width * 1.3);

        // Full blows also bend the metal as the wave passes.
        bend += (at - s.xy) / max(r, 1.) * full * force * .55
          * sin(q * .42) * exp(-q * q / 170.) * exp(-age * 1.35);

        flash += force * exp(-age * 3.2) * exp(-r / (8. + 7. * full));
        air += force * exp(-age * (2.4 - 1.1 * full)) * exp(-r / (16. + 34. * full));
      }

      vec2 metal = at - bend;
      float d = outline(at - bend * .55);
      // The end of the anvil behind the heading is out of focus.
      float soft = quietAmount > 0. ? (1. - smoothstep(focus.x, focus.y, pixel.x))
        * (1. - smoothstep(focus.z, focus.w, pixel.y)) : 0.;
      float edge = unit * (.7 + BLUR * .5 * soft);
      float inside = 1. - smoothstep(-edge, edge, d);
      float lit = lamp.z * exp(-dot(metal - lamp.xy, metal - lamp.xy) / 130.);

      vec2 fromMark = vec2(max(abs(at.x - mark.x) - mark.y - 5., 0.), at.y);
      float warmth = exp(-length(fromMark) / 7.);

      // Light in the air around the anvil.
      vec3 color = DARK;
      color += (1. - inside) * vec3(1., .36, .13)
        * (flash * .55 + warmth * warmth * (.05 + .13 * mark.z) + exp(-max(d, 0.) * .16) * air * .10);
      color += (1. - inside) * vec3(1., .9, .82) * exp(-max(d, 0.) * .33) * (.022 + .05 * lit);

      // Coals under the base, and a red light behind the whole anvil.
      vec2 toCoals = vec2(max(abs(at.x - 49.) - 30., 0.) * .55, at.y - HEIGHT);
      toCoals.y *= toCoals.y > 0. ? 1.5 : .75;
      color += (1. - inside) * EMBER * exp(-length(toCoals) / 7.) * (.135 + .05 * breath);
      color += (1. - inside) * RED * (exp(-max(d, 0.) * .55) * .13
        + exp(-max(d, 0.) * .22) * .035 + exp(-max(d, 0.) * .10) * (.055 + .02 * breath));

      // On a light page, that light stains the paper, and the anvil casts a shadow.
      vec3 page = light ? PAPER : DARK;
      if (light) {
        float beyond = max(abs(at.x - 49.) - 33., 0.), below = max(at.y - HEIGHT, 0.);
        float shadow = exp(-length(vec2(beyond, below * 3.)) / 3.5)
          * smoothstep(HEIGHT - 1., HEIGHT + 1.5, at.y);
        // Undo the fade at the outline, which would leave a pale line there.
        float stain = pow(max(color.r - DARK.r, 0.) / max(1. - inside, .02), 1.5);
        // More light would only get darker, so it levels off, and a hit glows instead.
        stain = .28 * (1. - exp(-stain / .28));
        color = PAPER * exp(-stain * vec3(.15, 2.7, 3.9)) * (1. - .26 * shadow);
        color = mix(color, vec3(1., .80, .40), min(flash, 1.) * .7);
      }

      if (inside > 0.) {
        vec2 e = vec2(.25, 0.);
        vec2 normal = normalize(vec2(
          outline(metal + e) - outline(metal - e),
          outline(metal + e.yx) - outline(metal - e.yx)) + 1e-5);
        float rim = exp(d * 1.5), up = max(0., -normal.y), down = max(0., normal.y);
        float side = abs(normal.x);

        vec2 place = onLine(metal);
        vec4 state = texture2D(board, (floor(place) + .5) / grid);
        vec3 turning = flap(state, fract(place));
        float engraving = turning.x * turning.z;
        float shade = .72 + .55 * random(floor(metal / vec2(.9, 1.8)));
        if (soft > 0.) {
          // The average of points in a spiral around this one.
          float sum = 0.;
          for (int i = 0; i < 28; i++) {
            float n = float(i) + .5, turn = n * 2.39996;
            vec2 near = metal + vec2(cos(turn), sin(turn)) * sqrt(n / 28.) * BLUR * soft * unit;
            near = onLine(near);
            vec4 cellState = texture2D(board, (floor(near) + .5) / grid);
            vec3 there = flap(cellState, fract(near));
            sum += there.x * there.z;
          }
          engraving = sum / 28.;
          shade = mix(shade, 1., soft);
          turning.y *= 1. - soft;
        }

        float h = heat + warmth * (.10 + .16 * mark.z);
        vec3 hot = glow(h);

        // Dark red metal, heated from below by the coals.
        float low = smoothstep(10., HEIGHT, metal.y);
        float flicker = .85 + .15 * sin(time * 1.3 + metal.x * .16) * sin(time * .9 - metal.x * .07);
        vec3 c = vec3(.074, .015, .014) + EMBER * .080 * low * low * flicker * (.85 + .15 * breath);
        c += rim * (up * vec3(1., .36, .28) * .17 + down * vec3(1., .30, .10) * .60 * low);
        c += rim * (side * mix(RED * .20, EMBER * .34, low) + RED * (.20 + .06 * breath));
        c += engraving * mix(vec3(.27, .080, .064), vec3(.46, .12, .05), low * low) * shade;

        // The moving flaps catch the light of the strike, and letters glow as they land.
        c += turning.y * (vec3(.020, .015, .012) + hot * .09 * smoothstep(0., .5, h));
        c += engraving * turning.y * (.05 + .35 * smoothstep(.02, .4, h)) * vec3(1., .72, .5);
        c += engraving * glow(state.a * .85) * state.a * .9;

        c += glow(min(h, .55)) * smoothstep(0., 1., h) * .24;
        c += engraving * hot * (.20 * shade + .95 * smoothstep(0., .9, h));
        c += engraving * vec3(1., .86, .74) * lit * .55 + vec3(1., .8, .65) * lit * .028;
        c += rim * (up * vec3(1., .90, .82) * .16 + side * vec3(1., .9, .82) * .045);
        c += rim * up * glow(h + .12) * smoothstep(.02, .6, h) * .8;
        c += rim * lit * vec3(1., .85, .7) * .25;

        // On a light page, pale metal with red letters and a soft red edge. Heat turns
        // the metal orange, then yellow.
        if (light) {
          float hotter = smoothstep(0., .9, h);
          vec3 plate = mix(vec3(.965, .850, .785), vec3(.975, .690, .560), low * low);
          plate = mix(plate, vec3(1., .56, .25), hotter * .9);
          plate = mix(plate, vec3(1., .80, .40), smoothstep(.6, 1.6, h));
          vec3 ink = mix(vec3(.69, .16, .10), vec3(.66, .05, .01), hotter);
          float inked = .66 * shade + .5 * hotter + .5 * state.a + .4 * lit;
          c = mix(plate, ink, engraving * min(inked, 1.));
          c = mix(c, vec3(.91, .30, .18), rim * .5);
          c -= turning.y * vec3(.03, .06, .07);
        }

        c = mix(page, c, 1. - quietAmount * soft);
        color = mix(color, c, inside);
      }

      // Noise hides banding.
      color += (random(gl_FragCoord.xy + fract(time)) - .5) * 1.6 / 255.;
      gl_FragColor = vec4(color, 1.);
    }`;

  forge(home.querySelector(".home-hero"));
  tidyCode(home);
  trace(home.querySelector(".home-model"));

  for (const button of home.querySelectorAll(".home-copy")) {
    const command = button.querySelector("code");
    const status = button.querySelector("[role=status]");
    let timer;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(command.textContent);
      } catch {
        // Select the command instead, so the reader can copy it.
        getSelection().selectAllChildren(command);
        return;
      }
      // Only the icon changes, so the button keeps its size.
      button.classList.add("home-copy--done");
      status.textContent = "Copied";
      clearTimeout(timer);
      timer = setTimeout(() => {
        button.classList.remove("home-copy--done");
        status.textContent = "";
      }, 1600);
    });
  }

  // -------------------------------------------------------------------------
  // The anvil
  // -------------------------------------------------------------------------

  function forge(hero) {
    const MODEL =
      '@rpcv2Json service CheeseShop { version: "1972-11-30" operations: [ListCheeses, OrderCheese, GetOrder] } ' +
      '@readonly @paginated(items: "cheeses") operation ListCheeses { output := { @required cheeses: CheeseNames } } ' +
      "operation OrderCheese { input := { @required cheese: String wrapping: Wrapping @idempotencyToken clientToken: String } " +
      "output := { @required orderId: String } errors: [OutOfStock] } " +
      '@error("client") structure OutOfStock { @required message: String } ';
    const CLIENT =
      "from cheeseshop import CheeseShop, AsyncCheeseShop from cheeseshop.models import OutOfStock " +
      "with CheeseShop(endpoint_uri=url) as client: for cheese in client.paginate_list_cheeses().items(): print(cheese) " +
      'try: order = client.order_cheese(cheese="Wensleydale") print(order.order_id) ' +
      "except OutOfStock as error: print(error.message) " +
      "client.wait_until_order_ready(order_id=order.order_id, max_wait_time=30) ";

    const HEIGHT = 51.82; // The anvil's height, in its own units.
    const FACE = 69; // The width of its striking face, up to the horn.
    const MAX_STRIKES = 8; // Matches the shader.
    const BEAT = 1.8; // Seconds.
    const SPEEDS = [0.7, 4]; // The slowest and fastest a line moves, in letters a second.

    // Every letter, with the space first, and the words of both texts. Long names can break
    // too, after a bracket, dot, or underscore.
    const LETTERS = [...new Set(` ${MODEL}${CLIENT}`)];
    const SPACE = 0;
    const PAGES = [MODEL, CLIENT].map((text) => text.trim().split(/ |(?<=[a-z][(._])/));
    // Letters turn through others of their kind, which keeps the look of the text.
    const KINDS = [/[a-z]/, /[A-Z0-9]/, /[^\w\s]|_/].map((kind) =>
      LETTERS.flatMap((c, i) => (kind.test(c) ? [i] : [])),
    );

    const intro = hero.querySelector(".home-intro");
    const more = hero.querySelector(".home-more");
    const heading = intro.querySelector("h1");
    const canvas = hero.querySelector(".home-anvil");
    const sparkCanvas = hero.querySelector(".home-sparks");
    const sparkContext = sparkCanvas.getContext("2d");
    const gl = canvas.getContext("webgl", { antialias: false, alpha: false });
    if (!gl) return;

    let uniforms = {};
    let width = 0;
    let height = 0;
    let density = 1;
    let light = false;
    let anvil = { x: 0, y: 0, scale: 1 };
    let quiet = { focus: [0, 0, 0, 0], amount: 0 }; // Softens the anvil behind the text.
    let board = { columns: 0, rows: 0, cells: [], state: new Uint8Array() };
    let page = 0; // Which of PAGES the board shows.
    let lines = []; // How far each line has moved, in cells, and its velocity.
    let mark = { x: 46, reach: 18, heat: 0 }; // Where the hammer lands on the face.
    let spot = 0.5; // Where it landed last, from 0 to 1 across that.

    let now = 0;
    let coals = 0; // The time for the coals' slow pulse, which stops while paused.
    let lastFrame = 0;
    let visible = true;
    let strikes = [];
    let sparks = [];
    let lamp = { x: 34, y: 20, light: 0, toX: 34, toY: 20, toLight: 0 };
    let recoil = { offset: 0, speed: 0 };
    let shake = 0;
    let shownHeat = -1;

    let holding = false;
    let charge = 0;
    let quietUntil = 0;
    let beat = 0;
    let nextBeat = 0.9;

    function compile() {
      const program = gl.createProgram();
      for (const [type, source] of [
        [gl.VERTEX_SHADER, VERTEX_SHADER],
        [gl.FRAGMENT_SHADER, FRAGMENT_SHADER],
      ]) {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        gl.attachShader(program, shader);
      }
      gl.bindAttribLocation(program, 0, "corner");
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return false;
      gl.useProgram(program);

      // One triangle that covers the canvas.
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

      for (const [unit, filter] of [
        [gl.TEXTURE0, gl.LINEAR], // letters
        [gl.TEXTURE1, gl.NEAREST], // board
        [gl.TEXTURE2, gl.NEAREST], // drift
      ]) {
        gl.activeTexture(unit);
        gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      }

      uniforms = {};
      const count = gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < count; i++) {
        const name = gl.getActiveUniform(program, i).name.replace("[0]", "");
        uniforms[name] = gl.getUniformLocation(program, name);
      }
      gl.uniform1i(uniforms.letters, 0);
      gl.uniform1i(uniforms.board, 1);
      gl.uniform1i(uniforms.drift, 2);
      return true;
    }

    /** Draw the letters, and write both texts on the board's lines. */
    function engrave() {
      const size = clamp(anvil.scale * 1.5, 9, 14.5);
      const rows = Math.round((HEIGHT * anvil.scale) / (size * 1.55));
      // In device pixels, so the letters stay sharp.
      const tileWidth = Math.round(size * 0.7 * density);
      const tileHeight = Math.round((HEIGHT * anvil.scale * density) / rows);
      const cellWidth = tileWidth / density / anvil.scale;
      const cellHeight = HEIGHT / rows;
      const columns = Math.ceil(130 / cellWidth); // Wider than the anvil, so lines loop out of sight.
      const across = 12;
      const down = Math.ceil(LETTERS.length / across);

      const sheet = document.createElement("canvas");
      sheet.width = across * tileWidth;
      sheet.height = down * tileHeight;
      const context = sheet.getContext("2d");
      context.font = `500 ${size * density}px "JetBrains Mono", monospace`;
      context.textAlign = "center";
      context.textBaseline = "middle";
      context.fillStyle = "#fff";
      LETTERS.forEach((letter, i) => {
        const x = ((i % across) + 0.5) * tileWidth;
        const y = (Math.floor(i / across) + 0.54) * tileHeight;
        context.fillText(letter, x, y);
      });
      gl.activeTexture(gl.TEXTURE0);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, sheet);
      gl.uniform2f(uniforms.tiles, across, down);
      gl.uniform2f(uniforms.grid, columns, rows);
      gl.uniform2f(uniforms.cell, cellWidth, cellHeight);

      const texts = PAGES.map((words) => writeLines(words, columns, rows));
      board = { columns, rows, cellWidth, cells: [], state: new Uint8Array(columns * rows * 4) };
      // Every other line goes the other way. Speeds are random, but never close to the last line's.
      const [slowest, fastest] = SPEEDS;
      let pace = Math.random();
      lines = Array.from({ length: rows }, (_, row) => {
        pace = (pace + 0.3 + 0.4 * Math.random()) % 1;
        const speed = slowest + (fastest - slowest) * pace;
        return lines[row] ?? { moved: 0, velocity: row % 2 ? -speed : speed };
      });
      for (let i = 0; i < columns * rows; i++) {
        const column = i % columns;
        const row = Math.floor(i / columns);
        const letters = texts.map((lines) => lines[row][column]);
        const order = texts.map((lines) => placeInWord(lines[row], column));
        const still = { start: 0, turns: 0, turned: 0, landing: 0, glow: 0 };
        board.cells.push({ at: i * 4, column, row, y: (row + 0.5) * cellHeight, letters, order, ...still });
        board.state.fill(letters[page], i * 4, i * 4 + 2);
      }
      showBoard();
    }

    /** Fill each line with whole words, and spread the room left over between them. */
    function writeLines(words, columns, rows) {
      const broken = (word) => /[(._]$/.test(word);
      let next = 0;
      return Array.from({ length: rows }, () => {
        const line = [];
        let length = 0;
        while (length + words[next % words.length].length + 1 <= columns) {
          const word = words[next++ % words.length];
          line.push(word);
          length += word.length + (broken(word) ? 0 : 1);
        }
        const last = line.length - 1;
        const gaps = line.filter((word, i) => i === last || !broken(word)).length;
        const room = columns - line.join("").length;
        let gap = 0;
        const text = line.map((word, i) => {
          if (i < last && broken(word)) return word;
          const spaces = Math.floor((room * (gap + 1)) / gaps) - Math.floor((room * gap) / gaps);
          gap++;
          return word + " ".repeat(spaces);
        });
        return [...text.join("")].map((c) => LETTERS.indexOf(c));
      });
    }

    function moveLines(elapsed) {
      const { columns, rows } = board;
      const bytes = new Uint8Array(rows * 4);
      lines.forEach((line, row) => {
        const step = REDUCED_MOTION || paused ? 0 : line.velocity * elapsed;
        line.moved = (line.moved + step + columns) % columns;
        const whole = Math.floor(line.moved);
        const fraction = Math.floor((line.moved - whole) * 65536);
        bytes.set([whole, fraction >> 8, fraction & 255], row * 4);
      });
      gl.activeTexture(gl.TEXTURE2);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, bytes);
    }

    /** Where a cell is across the anvil now, as its line moves. Matches onLine in the shader. */
    function positionOf({ column, row }) {
      return ((column + 0.5 + lines[row].moved) % board.columns) * board.cellWidth;
    }

    function placeInWord(line, n) {
      let place = 0;
      while (place < 12 && line[(n - place + line.length) % line.length] !== SPACE) place++;
      return place;
    }

    function showBoard() {
      const { columns, rows, state } = board;
      gl.activeTexture(gl.TEXTURE1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, columns, rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, state);
    }

    /** Turn over the letters a strike reaches. Only a full blow changes the text. */
    function shuffle(x, y, force) {
      const full = force >= 1;
      const reach = full ? Infinity : 6 + force * 22;
      if (full) page = 1 - page;
      for (const cell of board.cells) {
        const distance = Math.hypot(positionOf(cell) - x, cell.y - y);
        // A ragged edge, rather than a circle.
        if (distance > reach * (0.75 + 0.35 * Math.random())) continue;
        const letter = cell.letters[page];
        if (REDUCED_MOTION) {
          board.state.fill(letter, cell.at, cell.at + 2);
          continue;
        }
        // Spaces stay empty, so the words keep their shape.
        if (letter === SPACE && board.state[cell.at] === SPACE && !cell.turns) continue;
        if (!cell.turns) {
          // When the shader's shock wave gets here, then left to right through the word.
          const wave = (60 - Math.sqrt(Math.max(0, 3600 - 30 * distance))) / 15;
          cell.start = now + wave - 0.05 + cell.order[page] * 0.018;
          cell.turned = 0;
        }
        cell.turns = letter === SPACE ? 1 : (full ? 3 : 2) + Math.floor(Math.random() * 2);
        cell.landing = full ? 1 : 0.42 * force * (1 - distance / (reach * 1.15));
      }
      if (REDUCED_MOTION) showBoard();
    }

    function turnLetters(elapsed) {
      const { state } = board;
      let changed = false;
      for (const cell of board.cells) {
        if (cell.glow > 0) {
          cell.glow = cell.glow < 0.01 ? 0 : cell.glow * Math.exp(-elapsed * 3);
          state[cell.at + 3] = cell.glow * 255;
          changed = true;
        }
        if (!cell.turns || now < cell.start) continue;
        changed = true;
        if (cell.turned === 0) {
          const letter = cell.letters[page];
          const kind = KINDS.find((letters) => letters.includes(letter)) ?? KINDS[0];
          state[cell.at + 1] = cell.turns === 1 ? letter : kind[Math.floor(Math.random() * kind.length)];
        }
        // The last turns slow down, like a board settling.
        cell.turned += elapsed / ({ 1: 0.14, 2: 0.1 }[cell.turns] ?? 0.08);
        if (cell.turned >= 1) {
          state[cell.at] = state[cell.at + 1];
          cell.turned = 0;
          cell.turns--;
          if (cell.turns === 0) cell.glow = Math.max(cell.glow, cell.landing);
        }
        state[cell.at + 2] = cell.turned * 255;
      }
      if (changed) showBoard();
    }

    /** Place the anvil beside the text, or above it on a phone. */
    const isLight = () => document.body.dataset.mdColorScheme === "default";

    function layout() {
      light = isLight();
      width = hero.clientWidth;
      height = hero.clientHeight;
      density = Math.min(devicePixelRatio || 1, 2);

      const origin = hero.getBoundingClientRect();
      const bounds = (selector) => {
        const rect = intro.querySelector(selector).getBoundingClientRect();
        return {
          left: rect.left - origin.left,
          right: rect.right - origin.left,
          top: rect.top - origin.top,
          bottom: rect.bottom - origin.top,
        };
      };
      const title = bounds("h1");
      if (matchMedia("(max-width: 899px) and ((orientation: portrait) or (min-height: 700px))").matches) {
        // Fill the room that home.css leaves above the heading, in the middle. If it's
        // too wide, the excess runs off the flat end, so the horn stays in view.
        const top = matchMedia("(max-width: 599px)").matches ? 74 : 88;
        const size = (title.top - 30 - top) / (HEIGHT / 100);
        anvil = { x: Math.min((width - size) / 2, width - 8 - size), y: top, scale: size / 100 };
        Object.assign(mark, { x: 34, reach: 28 });
        quiet = { focus: [0, 0, 0, 0], amount: 0 };
      } else {
        const edge = width * 0.985;
        const buttons = bounds(".home-copy").right + 24;
        const size = Math.min((edge - title.right) / 0.8, (edge - buttons) / 0.837, height * 1.45);
        // The face runs behind the heading, and the base stays clear of the buttons.
        const left = Math.max(title.right - size * 0.2, buttons - size * 0.163);
        const top = (height - size * (HEIGHT / 100)) / 2 + 20;
        anvil = { x: left, y: top, scale: size / 100 };
        Object.assign(mark, { x: 46, reach: 18 }); // Clear of the heading.
        // Down to the gap between the anvil's face and its base.
        const focus = [title.right - 90, title.right + 170, title.bottom, title.bottom + 120];
        quiet = { focus, amount: light ? 0.5 : 0.6 };
      }

      // On whole device pixels, so the letters stay sharp.
      anvil.x = Math.round(anvil.x * density) / density;
      anvil.y = Math.round(anvil.y * density) / density;

      for (const target of [canvas, sparkCanvas]) {
        target.width = width * density;
        target.height = height * density;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
      engrave();
      draw(0);
    }

    /** Strike a point. A force of 1 or more is a full blow, which also shakes the anvil. */
    function strike(x, y, force) {
      strikes = [...strikes, { x, y, force, time: now }].slice(-MAX_STRIKES);
      mark.heat = Math.min(1, mark.heat + force * 0.27);
      shuffle(x, y, force);
      if (REDUCED_MOTION) return;

      dropEmber(Math.min(force, 1.2));
      recoil.speed += force * force * 62;
      if (force >= 1) shake = Math.min(4.5, force * 2.3);

      const size = clamp(anvil.scale / 10, 0.62, 1.25);
      const count = Math.min(80, Math.round(force * force * 25 + 3));
      for (let i = 0; i < count; i++) {
        const side = Math.random() < 0.5 ? -1 : 1;
        const angle = 0.12 + Math.random() ** 1.6 * 1.25;
        const speed = (160 + Math.random() * 520 * Math.min(1.5, force)) * size;
        sparks.push({
          x: anvil.x + x * anvil.scale,
          y: anvil.y + (y - 1) * anvil.scale,
          speedX: side * Math.cos(angle) * speed,
          speedY: -Math.sin(angle) * speed,
          life: 1,
          decay: 1 / (0.35 + Math.random() * 0.75),
          width: 0.6 + Math.random() * 0.9,
        });
      }
    }

    /** Send an ember down to the arrow at the bottom, which dips when it lands. */
    function dropEmber(force) {
      const [ember, arrow] = more.children;
      const fall = { duration: 520, easing: "cubic-bezier(.5, 0, .9, .6)" };
      ember.animate({ backgroundPosition: ["0 -100%, 0 0", "0 200%, 0 0"] }, fall);
      arrow.animate(
        [
          { transform: "none" },
          { transform: `translateY(${9 * force}px)`, stroke: "var(--home-hot)", offset: 0.25 },
          { transform: "none" },
        ],
        { delay: 460, duration: 900, easing: "ease-out" },
      );
    }

    /* A steady beat whose force never settles into a loop. Each beat steps around a
     * circle by the golden ratio. An eighth of the circle is a light tap, and the rest
     * is medium, so taps land 5, 8, or 13 beats apart. Full blows are the reader's. */
    function forceOf(n) {
      const golden = (Math.sqrt(5) - 1) / 2;
      if ((n * golden + 0.5) % 1 < 1 / 8) return 0.36;
      return 0.8 + 0.19 * ((n * Math.SQRT2) % 1);
    }

    function keepBeat() {
      if (REDUCED_MOTION || paused || now < nextBeat) return;
      const force = forceOf(beat++);
      nextBeat = Math.max(nextBeat + BEAT, now + BEAT * 0.6);
      if (holding || now < quietUntil) return;
      // Always at least 0.3 from the last blow.
      spot = (spot + 0.3 + 0.4 * Math.random()) % 1;
      strike(mark.x + (spot * 2 - 1) * mark.reach, 0, force);
    }

    function step(elapsed) {
      now += elapsed;
      if (!paused) coals += elapsed;
      keepBeat();
      const follow = Math.min(1, elapsed * 7);
      lamp.x += (lamp.toX - lamp.x) * follow;
      lamp.y += (lamp.toY - lamp.y) * follow;
      lamp.light += (lamp.toLight - lamp.light) * Math.min(1, elapsed * 3.5);
      charge = holding ? Math.min(1, charge + elapsed * 0.95) : Math.max(0, charge - elapsed * 4);
      mark.heat *= Math.exp(-elapsed * 0.75);
      shake *= Math.exp(-elapsed * 7.5);
      recoil.speed += (-recoil.offset * 620 - recoil.speed * 19) * elapsed;
      recoil.offset += recoil.speed * elapsed;
      turnLetters(elapsed);
      draw(elapsed);
    }

    /** Finish a scroll that stops between the hero and the next section. */
    function settle() {
      let direction = 0;
      let timer;
      addEventListener(
        "wheel",
        (event) => {
          if (event.ctrlKey || !hero.isConnected) return;
          direction = Math.sign(event.deltaY) || direction;
          clearTimeout(timer);
          timer = setTimeout(() => {
            const next = hero.offsetTop + hero.offsetHeight;
            if (!hero.isConnected || scrollY <= 0 || scrollY >= next) return;
            scrollTo({ top: direction > 0 ? next : 0, behavior: "smooth" });
          }, 140);
        },
        { passive: true },
      );
    }

    function draw(elapsed) {
      moveLines(elapsed);
      const shakeX = shake * Math.sin(now * 83);
      const shakeY = shake * Math.cos(now * 67);
      const strikeData = new Float32Array(MAX_STRIKES * 4);
      let heat = charge * 0.35;
      strikes.forEach(({ x, y, force, time }, i) => {
        const age = now - time;
        strikeData.set([x, y, age, age > 7 ? 0 : force], i * 4);
        heat += force * Math.exp(-age * 3.2) * 0.8;
      });
      heat = Math.min(1, heat);
      if (Math.abs(heat - shownHeat) > 0.004) {
        shownHeat = heat;
        heading.style.setProperty("--heat", heat.toFixed(3));
      }

      gl.uniform2f(uniforms.size, width, height);
      gl.uniform1f(uniforms.density, density);
      gl.uniform1f(uniforms.time, REDUCED_MOTION ? 0 : coals);
      gl.uniform1i(uniforms.light, light);
      gl.uniform1f(uniforms.breath, REDUCED_MOTION ? 0.5 : 0.5 + 0.5 * Math.sin(coals * 1.1));
      gl.uniform3f(uniforms.anvil, anvil.x + shakeX, anvil.y + recoil.offset + shakeY, anvil.scale);
      gl.uniform3f(uniforms.mark, mark.x, mark.reach, Math.min(1.3, mark.heat + charge * 0.9));
      gl.uniform4fv(uniforms.strikes, strikeData);
      gl.uniform3f(uniforms.lamp, lamp.x, lamp.y, lamp.light);
      gl.uniform4fv(uniforms.focus, quiet.focus);
      gl.uniform1f(uniforms.quietAmount, quiet.amount);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      drawSparks(elapsed);
    }

    function drawSparks(elapsed) {
      const context = sparkContext;
      context.setTransform(density, 0, 0, density, 0, 0);
      context.clearRect(0, 0, width, height);
      context.lineCap = "round";
      context.globalCompositeOperation = light ? "source-over" : "lighter";
      const face = anvil.y - 1;
      for (const spark of sparks) {
        spark.speedY += 900 * elapsed;
        spark.speedX *= 1 - 1.5 * elapsed;
        spark.speedY *= 1 - 0.6 * elapsed;
        spark.x += spark.speedX * elapsed;
        spark.y += spark.speedY * elapsed;
        spark.life -= spark.decay * elapsed;

        // Bounce off the anvil's face.
        const across = (spark.x - anvil.x) / anvil.scale;
        const landed = spark.speedY > 0 && spark.y > face && spark.y < face + 16;
        if (landed && across > 0 && across < FACE) {
          spark.y = face;
          spark.speedY *= -0.32;
          spark.speedX *= 0.7;
        }

        if (spark.life <= 0) continue;
        const color = light
          ? [232, 50 + 75 * spark.life, 10]
          : [255, 120 + 110 * spark.life, 50 + 130 * spark.life ** 2];
        context.strokeStyle = `rgb(${color.map(Math.round).join(" ")} / ${Math.min(1, spark.life * 1.6)})`;
        context.lineWidth = spark.width;
        context.beginPath();
        context.moveTo(spark.x - spark.speedX * 0.016, spark.y - spark.speedY * 0.016);
        context.lineTo(spark.x, spark.y);
        context.stroke();
      }
      sparks = sparks.filter((spark) => spark.life > 0);
    }

    function frame(milliseconds) {
      if (!hero.isConnected) {
        gl.getExtension("WEBGL_lose_context")?.loseContext();
        return;
      }
      const time = milliseconds / 1000;
      const elapsed = clamp(time - lastFrame, 0.001, 0.05);
      lastFrame = time;
      if (light !== isLight()) layout();
      if (visible && !document.hidden && !gl.isContextLost()) step(elapsed);
      requestAnimationFrame(frame);
    }

    // Point to light the engraving. Press to strike, and hold for a harder blow.
    const locate = (event) => {
      const origin = hero.getBoundingClientRect();
      return {
        x: (event.clientX - origin.left - anvil.x) / anvil.scale,
        y: (event.clientY - origin.top - anvil.y) / anvil.scale,
      };
    };
    const aim = (event) => {
      const { x, y } = locate(event);
      Object.assign(lamp, { toX: x, toY: y, toLight: 1 });
    };
    const release = () => {
      holding = false;
      lamp.toLight = 0;
    };
    hero.addEventListener("pointermove", (event) => {
      if (event.pointerType === "mouse" || holding) aim(event);
    });
    hero.addEventListener("pointerdown", (event) => {
      if (event.button || event.target.closest("a, button")) return;
      holding = true;
      charge = 0;
      aim(event);
    });
    hero.addEventListener("pointerup", (event) => {
      if (!holding) return;
      holding = false;
      quietUntil = now + 1.5;
      const { x, y } = locate(event);
      const onAnvil = x >= 0 && x <= 100 && y > 0 && y < HEIGHT;
      strike(onAnvil ? x : clamp(x, 3, 66), onAnvil ? y : 0, 1.5 + charge * 0.5);
      if (event.pointerType !== "mouse") lamp.toLight = 0;
    });
    hero.addEventListener("pointercancel", release);
    hero.addEventListener("pointerleave", release);

    (async () => {
      // The engraving needs the code font, which may still be loading.
      await document.fonts.load('500 12px "JetBrains Mono"').catch(() => {});
      if (!compile()) return;
      layout();
      if (REDUCED_MOTION) mark.heat = 0.5;
      else addPause(hero.querySelector(".home-pause"));

      // The heading's size also changes when its font loads.
      const resized = new ResizeObserver(layout);
      resized.observe(hero);
      resized.observe(heading);
      new IntersectionObserver(([entry]) => (visible = entry.isIntersecting)).observe(hero);
      canvas.addEventListener("webglcontextlost", (event) => event.preventDefault());
      canvas.addEventListener("webglcontextrestored", () => compile() && layout());
      more.addEventListener("click", (event) => {
        event.preventDefault();
        const behavior = REDUCED_MOTION ? "auto" : "smooth";
        hero.nextElementSibling.scrollIntoView({ behavior });
      });
      if (!REDUCED_MOTION && matchMedia("(min-width: 900px) and (min-height: 640px)").matches) settle();
      requestAnimationFrame(frame);
    })();
  }

  /** Show the button that pauses the anvil and the steps through the model. */
  function addPause(button) {
    const show = () => {
      button.classList.toggle("home-pause--paused", paused);
      button.setAttribute("aria-label", paused ? "Play animation" : "Pause animation");
    };
    button.addEventListener("click", () => {
      paused = !paused;
      localStorage.setItem("home-paused", paused);
      show();
    });
    show();
    button.hidden = false;
  }

  // -------------------------------------------------------------------------
  // The line from the model to the client
  // -------------------------------------------------------------------------

  /** Mark up both languages the same way, where the highlighter doesn't. */
  function tidyCode(root) {
    for (const token of root.querySelectorAll(".highlight :is(.n, .nd, .vc)")) {
      const text = token.textContent;
      if (token.matches(".n") && /^[A-Z]/.test(text)) token.className = "nc";
      else if (text === ":=" || text === "=") token.className = "o";
      else if (text === "input" || text === "output") token.className = "nl";
    }
    // Indentation, which home.css narrows on phones.
    for (const anchor of root.querySelectorAll(".highlight code > span > a")) {
      const next = anchor.nextSibling;
      if (next?.nodeType !== Node.TEXT_NODE || !/^ +$/.test(next.data)) continue;
      const indent = document.createElement("span");
      indent.className = "w";
      next.replaceWith(indent);
      indent.append(next);
    }
  }

  function trace(root) {
    const parts = [...root.querySelectorAll(".home-parts button")];
    const [model, client] = root.querySelectorAll(".home-panel");
    const ribbon = root.querySelector(".home-join svg");
    const caption = root.querySelector(".home-join p");
    const codes = [model.querySelector("code"), ...client.querySelectorAll(".tabbed-block code")];
    const tabs = [...client.querySelectorAll(".tabbed-set > input")];
    let current = parts[0];
    let blocks = []; // The lines to mark in each of codes.
    // The top and bottom of the mark in the model, then in the client, then how far
    // each has scrolled.
    let shape = null;
    let motion = 0;
    let visible = false;
    let picked = false;

    /** The line that contains some text, with its traits and the rest of its block. */
    function findBlock(code, text) {
      const lines = [...code.children];
      const content = lines.map((line) => line.textContent.trimEnd());
      let first = content.findIndex((line) => line.includes(text));
      let last = first;
      const closer = { "{": "}", "(": ")" }[content[first].at(-1)];
      if (closer) {
        const end = content[first].match(/^ */)[0] + closer;
        while (!content[last].startsWith(end)) last++;
      }
      while (/^ *(@|\/\/\/)/.test(content[first - 1])) first--;
      return lines.slice(first, last + 1);
    }

    /** The model, and whichever of the client's tabs is showing. */
    const showing = () => [0, 1 + tabs.findIndex((tab) => tab.checked)];

    /** Draw the mark as one shape, from the model's lines across to the client's. */
    function drawMark() {
      const { top: origin, width } = ribbon.getBoundingClientRect();
      const pair = showing().map((i) => codes[i]);
      // On small screens, each panel is a window that moves to the marked lines.
      pair.forEach((code, i) => (code.scrollTop = shape[4 + i]));
      const scrolled = pair.map((code) => code.scrollTop);
      const offsets = pair.map((code, i) => code.getBoundingClientRect().top - origin - scrolled[i]);
      const [top, bottom, toTop, toBottom] = shape.slice(0, 4).map((y, i) => y + offsets[i >> 1]);
      const middle = width / 2;
      // Over the panels' borders, which are 1px wide.
      ribbon.firstElementChild.setAttribute(
        "d",
        `M-1 ${top}H0C${middle} ${top} ${middle} ${toTop} ${width} ${toTop}H${width + 1}` +
          `V${toBottom}H${width}C${middle} ${toBottom} ${middle} ${bottom} 0 ${bottom}H-1Z`,
      );
      pair.forEach((code, i) => {
        code.style.setProperty("--mark-top", `${shape[i * 2] - scrolled[i]}px`);
        code.style.setProperty("--mark-height", `${shape[i * 2 + 1] - shape[i * 2]}px`);
      });
    }

    /** Move the mark to the current part. */
    function moveMark(animate) {
      const lines = showing().flatMap((i) => {
        const origin = codes[i].getBoundingClientRect().top - codes[i].scrollTop;
        const [first, last] = [blocks[i][0], blocks[i].at(-1)];
        return [first.getBoundingClientRect().top - origin, last.getBoundingClientRect().bottom - origin];
      });
      const scrolls = showing().map((i, n) => {
        const code = codes[i];
        // By whole lines, so none is cut in half.
        const line = parseFloat(getComputedStyle(code).lineHeight);
        const middle = (lines[n * 2] + lines[n * 2 + 1] - code.clientHeight) / 2;
        return clamp(Math.round(middle / line) * line, 0, code.scrollHeight - code.clientHeight);
      });
      const target = [...lines, ...scrolls];
      cancelAnimationFrame(motion);
      if (!animate || !shape || REDUCED_MOTION) {
        shape = target;
        drawMark();
        return;
      }
      const from = shape;
      const start = performance.now();
      const move = (time) => {
        const progress = clamp((time - start) / 450, 0, 1);
        const eased = 1 - (1 - progress) ** 3;
        shape = target.map((value, i) => from[i] + (value - from[i]) * eased);
        drawMark();
        if (progress < 1) motion = requestAnimationFrame(move);
      };
      motion = requestAnimationFrame(move);
    }

    function select(part) {
      current = part;
      for (const other of parts) other.setAttribute("aria-pressed", other === part);
      const { model: modelText, client: clientText } = part.dataset;
      blocks = codes.map((code, i) => findBlock(code, i ? clientText : modelText));
      caption.textContent = part.querySelector("span").textContent;
      moveMark(true);
    }

    // Step through the parts until the reader picks one.
    const timer = setInterval(() => {
      if (!root.isConnected) clearInterval(timer);
      else if (visible && !document.hidden && !REDUCED_MOTION && !paused) {
        select(parts[(parts.indexOf(current) + 1) % parts.length]);
      }
    }, 3400);

    for (const part of parts) {
      const pick = () => {
        clearInterval(timer);
        if (current !== part) select(part);
      };
      part.addEventListener("click", () => {
        picked = true;
        pick();
      });
      part.addEventListener("focus", pick);
      part.addEventListener("pointerenter", (event) => {
        // Only a preview, which a click settles.
        if (event.pointerType === "mouse" && !picked) pick();
      });
    }
    for (const panel of [model, client]) {
      // Reading the code stops it too.
      panel.addEventListener("pointerdown", () => clearInterval(timer));

      // On phones, home.css shows a few lines at a time, and this button.
      const button = document.createElement("button");
      const name = panel === model ? "the model" : "the client";
      button.type = "button";
      button.className = "home-expand";
      const show = (open) => {
        panel.classList.toggle("home-panel--open", open);
        button.setAttribute("aria-expanded", open);
        button.setAttribute("aria-label", `${open ? "Show less" : "Show all"} of ${name}`);
        button.textContent = open ? "Show less" : "Show all";
      };
      button.addEventListener("click", () => {
        clearInterval(timer);
        show(!panel.classList.contains("home-panel--open"));
        moveMark(false);
      });
      show(false);
      panel.append(button);
    }
    client.addEventListener("change", () => moveMark(false));

    select(current);
    new ResizeObserver(() => moveMark(false)).observe(root);
    new IntersectionObserver(([entry]) => (visible = entry.isIntersecting), {
      threshold: 0.3,
    }).observe(root.querySelector(".home-trace"));
  }
})();
