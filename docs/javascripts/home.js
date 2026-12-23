/* The landing page's anvil, and the line between its two code samples.
 *
 * A fragment shader draws the anvil, its engraved code, and the heat from the last
 * few strikes. A second canvas draws the sparks. Positions on the anvil are in
 * units of 1/100 of its width, from its top left corner.
 *
 * The theme runs this again whenever it swaps the page in, so nothing here is
 * global, and each run stops once its page is gone. */
(() => {
  const home = document.querySelector(".home");
  if (!home) return;

  const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

  const VERTEX_SHADER = `
    attribute vec2 corner;
    void main() { gl_Position = vec4(corner, 0., 1.); }`;

  const FRAGMENT_SHADER = `
    precision highp float;
    uniform vec2 size;         // Of the canvas, in CSS pixels.
    uniform float density;     // Device pixels per CSS pixel.
    uniform float time;
    uniform vec3 anvil;        // x, y, pixels per unit.
    uniform vec3 bar;          // Center, half width, heat.
    uniform vec4 strikes[8];   // x, y, age, force.
    uniform vec3 lamp;         // x, y, brightness.
    uniform vec4 flip;         // x, y, radius, and 1 for the client's code.
    uniform vec4 quietBox;     // Center and half sizes, in pixels.
    uniform float quietAmount;
    uniform sampler2D code;    // The model in red, the client in green.

    const vec3 BACKGROUND = vec3(.0275, .0235, .0235);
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

        // Every blow heats the metal near it.
        heat += min(force, 1.2) * .8 * exp(-age * 1.5) * ring(r, 5. + age * 4.5);

        // The shock wave. Light taps fade nearby. Full blows cross the anvil, ring
        // behind the front, and come back off the base.
        float q = r - front, width = 1.7 + age * (2.2 + full * 1.6);
        float wave = force * exp(-r / (13. + 130. * full)) * exp(-age * (2. - 1.05 * full));
        heat += wave * (.55 + .42 * full) * ring(q, width);
        heat += wave * full * (.34 * ring(q + 13., width) + .20 * ring(q + 25., width));
        float echo = length(at - vec2(s.x, 2. * HEIGHT - s.y)) - front;
        heat += force * full * .34 * exp(-age * 1.05) * ring(echo, width * 1.3);

        // Full blows also bend the metal as the wave passes.
        bend += (at - s.xy) / max(r, 1.) * full * force * .95
          * sin(q * .42) * exp(-q * q / 170.) * exp(-age * 1.35);

        flash += force * exp(-age * 3.2) * exp(-r / (8. + 7. * full));
        air += force * exp(-age * (2.4 - 1.1 * full)) * exp(-r / (16. + 34. * full));
      }

      vec2 metal = at - bend;
      float d = outline(at - bend * .55);
      float inside = 1. - smoothstep(-unit * .7, unit * .7, d);
      float lit = lamp.z * exp(-dot(metal - lamp.xy, metal - lamp.xy) / 130.);

      vec2 fromBar = at - vec2(bar.x, -.78);
      float barDistance = length(max(abs(fromBar) - vec2(bar.y - .7, .08), 0.)) - .7;
      float barLight = exp(-length(max(abs(fromBar) - vec2(bar.y, 0.), 0.)) / 7.);

      // Light in the air around the anvil.
      vec3 color = BACKGROUND;
      color += (1. - inside) * vec3(1., .36, .13)
        * (flash * .55 + barLight * barLight * (.05 + .13 * bar.z) + exp(-max(d, 0.) * .16) * air * .10);
      color += (1. - inside) * vec3(1., .9, .82) * exp(-max(d, 0.) * .33) * (.022 + .05 * lit);

      if (inside > 0.) {
        vec2 e = vec2(.25, 0.);
        vec2 normal = normalize(vec2(
          outline(metal + e) - outline(metal - e),
          outline(metal + e.yx) - outline(metal - e.yx)) + 1e-5);
        float rim = exp(d * 1.5), up = max(0., -normal.y), side = abs(normal.x);

        vec2 text = texture2D(code, metal / vec2(100., HEIGHT)).rg;
        float flipped = 1. - smoothstep(-1.5, 1.5, length(metal - flip.xy) - flip.z);
        float engraving = mix(text.r, text.g, mix(1. - flip.w, flip.w, flipped));
        float shade = .72 + .55 * random(floor(metal / vec2(.9, 1.8)));

        float h = heat + barLight * (.10 + .16 * bar.z);
        vec3 hot = glow(h);
        vec3 c = vec3(.040, .035, .034) * (1.1 - metal.y * .010);
        c += hot * smoothstep(0., 1., h) * .16;
        c += engraving * hot * (.20 * shade + .95 * smoothstep(0., .9, h));
        c += engraving * vec3(1., .86, .74) * lit * .55 + vec3(1., .8, .65) * lit * .028;
        c += rim * (up * vec3(1., .90, .82) * .16 + side * vec3(1., .9, .82) * .045);
        c += rim * up * glow(h + .12) * smoothstep(.02, .6, h) * .8;
        c += rim * lit * vec3(1., .85, .7) * .25;

        float outsideText = length(max(abs(pixel - quietBox.xy) - quietBox.zw, 0.));
        c = mix(BACKGROUND, c, 1. - quietAmount * (1. - smoothstep(0., 56., outsideText)));
        color = mix(color, c, inside);
      }

      // The bar on the anvil's face.
      float ends = 1. - pow(min(1., abs(fromBar.x) / bar.y), 3.);
      vec3 barColor = glow((.17 + .5 * bar.z) * (.45 + .55 * ends) + heat * .55);
      barColor *= (.42 + .40 * (.5 - .5 * fromBar.y / .78) + .25 * bar.z) * (.5 + .5 * ends);
      color = mix(color, barColor, 1. - smoothstep(-unit, unit, barDistance));

      // Noise hides banding, and the bottom fades into the page.
      color += (random(gl_FragCoord.xy + fract(time)) - .5) * 1.6 / 255.;
      color = mix(BACKGROUND, color, 1. - smoothstep(size.y - 90., size.y, pixel.y));
      gl_FragColor = vec4(color, 1.);
    }`;

  forge(home.querySelector(".home-hero"));
  trace(home.querySelector(".home-trace"));

  for (const button of home.querySelectorAll(".home-copy")) {
    const label = button.querySelector("span");
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        label.textContent = "Copied";
      } catch {
        label.textContent = "Copy failed";
      }
      setTimeout(() => (label.textContent = button.dataset.copy), 1400);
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

    const intro = hero.querySelector(".home-intro");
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
    let anvil = { x: 0, y: 0, scale: 1 };
    let quiet = { box: [0, 0, 0, 0], amount: 0 }; // Dims the anvil behind the text.
    let bar = { x: 36, width: 11, heat: 0 }; // The metal being worked.

    let now = 0;
    let lastFrame = 0;
    let visible = true;
    let strikes = [];
    let sparks = [];
    let flip = { x: 34, y: 0, time: -9, toClient: 0 }; // Swaps the engraved code.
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

      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

      uniforms = {};
      const count = gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < count; i++) {
        const name = gl.getActiveUniform(program, i).name.replace("[0]", "");
        uniforms[name] = gl.getUniformLocation(program, name);
      }
      return true;
    }

    /** Draw the code as a texture, with the model in red and the client in green. */
    function engrave() {
      const fullWidth = 100 * anvil.scale;
      const texture = document.createElement("canvas");
      texture.width = Math.min(fullWidth * density, gl.getParameter(gl.MAX_TEXTURE_SIZE), 4096);
      texture.height = (texture.width * HEIGHT) / 100;
      const size = clamp(anvil.scale * 1.12, 7.5, 12.5) * (texture.width / fullWidth);
      const column = size * 0.68;
      const line = size * 1.62;

      const context = texture.getContext("2d");
      context.fillStyle = "#000";
      context.fillRect(0, 0, texture.width, texture.height);
      context.font = `500 ${size}px "JetBrains Mono", monospace`;
      context.textAlign = "center";
      context.textBaseline = "middle";
      context.globalCompositeOperation = "lighter";
      let i = 0;
      for (let y = line * 0.8; y < texture.height; y += line) {
        for (let x = column * 0.8; x < texture.width - column * 0.4; x += column) {
          context.fillStyle = "#f00";
          context.fillText(MODEL[i % MODEL.length], x, y);
          context.fillStyle = "#0f0";
          context.fillText(CLIENT[i % CLIENT.length], x, y);
          i++;
        }
      }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, texture);
    }

    /** Place the anvil beside the text, or behind it on a phone. */
    function layout() {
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
      const tagline = bounds(".home-tagline");
      const notice = bounds(".home-notice");
      // The shader takes a center and half sizes.
      const box = (left, top, right, bottom) => [
        (left + right) / 2,
        (top + bottom) / 2,
        (right - left) / 2,
        (bottom - top) / 2,
      ];

      if (width < 700) {
        // Only the flat end runs off the screen, so the horn stays in view.
        const size = width * 1.32;
        const top = Math.max(100, title.top - size * (HEIGHT / 100) * 0.6);
        anvil = { x: width - 8 - size, y: top, scale: size / 100 };
        bar.x = 45;
        quiet = { box: box(0, title.top + 36, width, notice.bottom), amount: 0.62 };
      } else {
        const size = Math.min((width * 0.985 - title.right) / 0.88, height * 1.45);
        const top = (height - size * (HEIGHT / 100)) / 2 + 20;
        anvil = { x: title.right - size * 0.12, y: top, scale: size / 100 };
        bar.x = 36;
        const right = Math.max(title.right - 30, tagline.right);
        quiet = { box: box(title.left, title.top + 20, right, notice.bottom), amount: 0.6 };
      }

      for (const target of [canvas, sparkCanvas]) {
        target.width = width * density;
        target.height = height * density;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
      engrave();
      draw(0);
    }

    /** Strike a point. A force above 1 is a full blow, which also shakes the page. */
    function strike(x, y, force, swapCode) {
      strikes = [...strikes, { x, y, force, time: now }].slice(-MAX_STRIKES);
      bar.heat = Math.min(1, bar.heat + force * 0.27);
      if (swapCode) flip = { x, y, time: now, toClient: 1 - flip.toClient };
      if (REDUCED_MOTION) return;

      recoil.speed += force * force * 62;
      if (force > 1) shake = Math.min(4.5, force * 2.3);
      bar.width = Math.min(14, bar.width + force * 0.12);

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

    /* A steady beat whose force never settles into a loop. Each beat steps around a
     * circle by the golden ratio. A fifth of the circle is a full blow, a fifth is a
     * light tap, and the rest is medium. The tap's arc is one step before the blow's,
     * so a tap always sets up a blow, and blows land 3, 5, or 8 beats apart. */
    function forceOf(n) {
      const golden = (Math.sqrt(5) - 1) / 2;
      const share = 1 / 5;
      const position = (n * golden + 0.5) % 1;
      if (position < share) return 1.8;
      if ((position + golden) % 1 < share) return 0.36;
      return 0.74 + 0.24 * ((n * Math.SQRT2) % 1);
    }

    function keepBeat() {
      if (REDUCED_MOTION || now < nextBeat) return;
      const force = forceOf(beat++);
      nextBeat = Math.max(nextBeat + BEAT, now + BEAT * 0.6);
      if (holding || now < quietUntil) return;
      const full = force > 1;
      if (full) bar.width = 11;
      strike(bar.x + (full ? 0 : (Math.random() - 0.5) * 11), 0, force, full);
    }

    function step(elapsed) {
      now += elapsed;
      keepBeat();
      const follow = Math.min(1, elapsed * 7);
      lamp.x += (lamp.toX - lamp.x) * follow;
      lamp.y += (lamp.toY - lamp.y) * follow;
      lamp.light += (lamp.toLight - lamp.light) * Math.min(1, elapsed * 3.5);
      charge = holding ? Math.min(1, charge + elapsed * 0.95) : Math.max(0, charge - elapsed * 4);
      bar.heat *= Math.exp(-elapsed * 0.75);
      shake *= Math.exp(-elapsed * 7.5);
      recoil.speed += (-recoil.offset * 620 - recoil.speed * 19) * elapsed;
      recoil.offset += recoil.speed * elapsed;
      draw(elapsed);
    }

    function draw(elapsed) {
      const shakeX = shake * Math.sin(now * 83);
      const shakeY = shake * Math.cos(now * 67);
      intro.style.transform =
        shake > 0.05
          ? `translate(${(shakeX * 0.4).toFixed(2)}px, ${(shakeY * 0.4 + recoil.offset * 0.3).toFixed(2)}px)`
          : "";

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
      gl.uniform1f(uniforms.time, now);
      gl.uniform3f(uniforms.anvil, anvil.x + shakeX, anvil.y + recoil.offset + shakeY, anvil.scale);
      gl.uniform3f(uniforms.bar, bar.x, bar.width, Math.min(1.3, bar.heat + charge * 0.9));
      gl.uniform4fv(uniforms.strikes, strikeData);
      gl.uniform3f(uniforms.lamp, lamp.x, lamp.y, lamp.light);
      gl.uniform4f(uniforms.flip, flip.x, flip.y, (now - flip.time) * 50, flip.toClient);
      gl.uniform4fv(uniforms.quietBox, quiet.box);
      gl.uniform1f(uniforms.quietAmount, quiet.amount);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      drawSparks(elapsed);
    }

    function drawSparks(elapsed) {
      const context = sparkContext;
      context.setTransform(density, 0, 0, density, 0, 0);
      context.clearRect(0, 0, width, height);
      context.lineCap = "round";
      context.globalCompositeOperation = "lighter";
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
        const green = Math.round(120 + 110 * spark.life);
        const blue = Math.round(50 + 130 * spark.life ** 2);
        context.strokeStyle = `rgb(255 ${green} ${blue} / ${Math.min(1, spark.life * 1.6)})`;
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
      strike(onAnvil ? x : clamp(x, 3, 66), onAnvil ? y : 0, 0.95 + charge * 1.05, true);
      if (event.pointerType !== "mouse") lamp.toLight = 0;
    });
    hero.addEventListener("pointercancel", release);
    hero.addEventListener("pointerleave", release);

    (async () => {
      // The engraving needs the code font, which may still be loading.
      await document.fonts.load('500 12px "JetBrains Mono"').catch(() => {});
      if (!compile()) return;
      layout();
      if (REDUCED_MOTION) bar.heat = 0.5;

      // The heading's size also changes when its font loads.
      const resized = new ResizeObserver(layout);
      resized.observe(hero);
      resized.observe(heading);
      new IntersectionObserver(([entry]) => (visible = entry.isIntersecting)).observe(hero);
      canvas.addEventListener("webglcontextlost", (event) => event.preventDefault());
      canvas.addEventListener("webglcontextrestored", () => compile() && layout());
      requestAnimationFrame(frame);
    })();
  }

  // -------------------------------------------------------------------------
  // The line from the model to the client
  // -------------------------------------------------------------------------

  function trace(root) {
    const CAPTIONS = {
      service: "A service becomes a client class.",
      paginator: "A trait becomes a paginator.",
      operation: "An operation becomes a method.",
      input: "An input member becomes a typed argument.",
      output: "An output member becomes an attribute.",
      error: "An error becomes an exception.",
    };
    const names = Object.keys(CAPTIONS);
    const buttons = [...root.querySelectorAll("[data-name]")];
    const caption = root.querySelector(".home-caption");
    const line = root.querySelector("svg path");
    let current = names[0];
    let visible = false;

    function route() {
      const origin = root.getBoundingClientRect();
      const [from, to] = buttons
        .filter((button) => button.dataset.name === current)
        .map((button) => button.getBoundingClientRect());
      const startX = from.left - origin.left;
      const startY = from.bottom - origin.top + 2;
      const endY = to.bottom - origin.top + 2;
      const sideBySide = matchMedia("(min-width: 920px)").matches;
      // Between the samples, or down the right edge when they're stacked.
      const turnX = sideBySide ? origin.width / 2 - 14 : origin.width + 7;
      const endX = (sideBySide ? to.right : to.left) - origin.left;
      const down = Math.sign(endY - startY) || 1;
      const across = sideBySide ? 1 : -1;
      const radius = Math.min(12, Math.abs(endY - startY) / 2);
      line.setAttribute(
        "d",
        `M${startX} ${startY}H${turnX - radius}` +
          `Q${turnX} ${startY} ${turnX} ${startY + radius * down}V${endY - radius * down}` +
          `Q${turnX} ${endY} ${turnX + radius * across} ${endY}H${endX}`,
      );
    }

    function select(name) {
      current = name;
      caption.textContent = CAPTIONS[name];
      for (const button of buttons) {
        button.setAttribute("aria-pressed", button.dataset.name === name);
      }
      route();
      if (REDUCED_MOTION) return;
      const length = line.getTotalLength();
      line.animate(
        [
          { strokeDasharray: length, strokeDashoffset: length },
          { strokeDasharray: length, strokeDashoffset: 0 },
        ],
        { duration: 900, easing: "cubic-bezier(.65, 0, .15, 1)" },
      );
    }

    // Step through the names until the reader picks one.
    const timer = setInterval(() => {
      if (!root.isConnected) clearInterval(timer);
      else if (visible && !document.hidden && !REDUCED_MOTION) {
        select(names[(names.indexOf(current) + 1) % names.length]);
      }
    }, 3400);

    for (const button of buttons) {
      const pick = () => {
        clearInterval(timer);
        if (current !== button.dataset.name) select(button.dataset.name);
      };
      button.addEventListener("click", pick);
      button.addEventListener("focus", pick);
      button.addEventListener("pointerenter", (event) => {
        if (event.pointerType === "mouse") pick();
      });
    }

    new ResizeObserver(route).observe(root);
    new IntersectionObserver(([entry]) => (visible = entry.isIntersecting), {
      threshold: 0.3,
    }).observe(root);
    select(current);
  }
})();
