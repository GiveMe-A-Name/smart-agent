// Local right-handed coordinates in metres: x right, y up, z towards the tips.
// Keep both poses and the inset in the skier’s local frame. Only user input rotates the view.
const Ski3D = (() => {
  "use strict";
  const library = new Map();
  function register(id, def) {
    if (
      library.has(id) ||
      !["skis", "legs", "body", "hands", "shoulders"].includes(def.focus) ||
      typeof def.motion !== "function" ||
      (def.speed !== undefined && !(Number.isFinite(def.speed) && def.speed > 0)) ||
      !def.title ||
      !def.cue ||
      !def.error ||
      !def.correct
    )
      throw Error("Invalid / duplicate motion: " + id);
    library.set(id, def);
  }
  const smooth = (t) => {
    t = Math.min(1, Math.max(0, t));
    return t * t * (3 - 2 * t);
  };
  // Integrate the route in snow coordinates. Bring each earlier tail mark
  // into the current skier frame so the track curves while the rig stays fixed.
  // Cache by clip so a jump to the peak matches forward or reverse playback.
  const paths = new WeakMap();
  function lesson(clip, k, times) {
    const def = library.get(clip.comparison.action);
    if (!def?.speed) return sample(clip, k, times);
    let path = paths.get(clip);
    if (!path || path.times !== times) {
      path = { times, frames: [] };
      paths.set(clip, path);
    }
    const frames = path.frames;
    const index = k - clip.start;
    while (frames.length <= index) {
      const f = clip.start + frames.length;
      const pair = sample(clip, f, times);
      for (const key of ["good", "error"]) {
        const p = pair[key],
          previous = frames.at(-1)?.[key];
        const distance = previous ? (times[f] - times[f - 1]) * def.speed : 0;
        const tangent = previous ? (p.heading + previous.heading) / 2 : p.heading;
        const x = (previous?.snow.x ?? 0) + distance * sin(tangent);
        const z = (previous?.snow.z ?? 0) + distance * cos(tangent);
        const traces = p.legs.map((leg, i) => {
          const tail = leg.tail;
          const samples = frames.slice(-11).map((item) => {
            const prev = item[key],
              t = rot(prev.legs[i].tail, prev.heading);
            return rot([prev.snow.x - x + t[0], 0, prev.snow.z - z + t[2]], -p.heading);
          });
          samples.push([tail[0], 0, tail[2]]);
          return samples;
        });
        p.snow = { x, z, traces, travel: (previous?.snow.travel ?? 0) + distance };
      }
      frames.push(pair);
    }
    return frames[index];
  }
  function sample(clip, k, times) {
    const c = clip.comparison,
      def = library.get(c.action);
    if (!def) throw Error("未注册动作 " + c.action);
    const [a, m, b] = c.timing,
      at = times[k];
    const ramp = (i, j) => smooth((at - times[i]) / (times[j] - times[i]));
    const turn = { left: -1, right: 1, straight: 0 }[c.turn];
    const context = {
      times,
      turn,
      side: { left: -1, right: 1 }[c.side] || -turn || 1,
      frame: k,
      comparison: c,
      progress: (at - times[clip.start]) / (times[clip.end] - times[clip.start]),
      peak: (times[m] - times[clip.start]) / (times[clip.end] - times[clip.start]),
      intensity: k <= m ? ramp(a, m) : 1 - ramp(m, b),
      ramp,
      smooth,
    };
    const make = (bad) => {
      const ctx = { ...context, bad };
      try {
        return pose(ctx, def.motion(ctx));
      } catch (error) {
        throw Error(c.action + " " + (bad ? "error" : "reference") + " F" + k + ": " + error.message);
      }
    };
    return { def, good: make(false), error: make(true), context };
  }
  const { sin, cos, sqrt, abs, hypot, PI } = Math,
    rad = PI / 180,
    add = (a, b, k = 1) => a.map((v, i) => v + k * b[i]),
    sub = (a, b) => add(a, b, -1),
    mul = (a, k) => a.map((x) => x * k),
    len = (a) => hypot(...a),
    unit = (a) => mul(a, 1 / len(a)),
    mix = (a, b, k) => add(a, sub(b, a), k),
    dot = (a, b) => a.reduce((t, v, i) => t + v * b[i], 0),
    cross = ([x, y, z], [a, b, c]) => [y * c - z * b, z * a - x * c, x * b - y * a],
    Y = [0, 1, 0],
    X = [1, 0, 0],
    Z = [0, 0, 1],
    rot = ([x, y, z], r) => [x * cos(r) + z * sin(r), y, z * cos(r) - x * sin(r)];
  // Intersection of two fixed-length bones. Reject impossible targets rather
  // than stretching the limbs when an authored movement exceeds their reach.
  function joint(a, b, l, m, dir) {
    const v = sub(b, a),
      d = len(v),
      u = unit(v),
      h = (l * l - m * m + d * d) / (2 * d);
    if (!(d > abs(l - m) && d < l + m)) throw Error("Joint target out of reach: " + d);
    return add(add(a, u, h), unit(add(dir, u, -dot(dir, u))), sqrt(l * l - h * h));
  }
  // The shin follows the boot cuff in the frontal plane. Solve its forward
  // flexion in the plane spanned by this ski's normal and its longitudinal axis.
  function cuffKnee(ankle, hip, normal, axis) {
    const v = sub(hip, ankle),
      y = dot(v, normal),
      z = dot(v, axis);
    const q = (dot(v, v) + 0.43 ** 2 - 0.44 ** 2) / (0.86 * hypot(y, z));
    if (abs(q) > 1) throw Error("Unreachable edge stance");
    const flex = Math.atan2(z, y) + Math.acos(q);
    return add(add(ankle, normal, 0.43 * cos(flex)), axis, 0.43 * sin(flex));
  }
  function pose(ctx, target) {
    const { turn, progress, frame } = ctx;
    const {
      lean: e = turn * sin(PI * progress),
      heading = 0,
      hipLift = 0,
      hipShift = 0,
      hipForward = 0,
      shoulderYaw = 0,
      pitch = 0,
      roll = 0,
    } = target;
    if (!Number.isFinite(heading)) throw Error("Invalid path heading");
    const edge = 0.304 * e,
      up = [sin(edge), cos(edge), 0],
      H = [0.238 * e + hipShift, 0.922 - 0.035 * e * e + hipLift, -0.092 + hipForward],
      torso = rot(unit([-0.075 * e + roll, 1, 0.39 + 0.075 * e * e + pitch]), shoulderYaw),
      S = add(H, torso, 0.508),
      side = unit(cross(torso, rot(Z, shoulderYaw))),
      forward = cross(side, torso),
      head = add(add(S, Y, 0.199), forward, 0.052),
      legs = [];
    for (const s of [-1, 1]) {
      const {
        skiYaw = 0,
        bank,
        spread = 0,
        lead = 0,
        handOut = 0,
        handForward = 0,
        handLift = 0,
        poleOut = 0,
        highlight = true,
      } = target.leg?.(s) || {};
      const axis = rot(Z, skiYaw),
        normal = bank === undefined ? rot(up, skiYaw) : rot([sin(bank), cos(bank), 0], skiYaw),
        lift =
          bank === undefined ? 0.013 + 0.047 * abs(sin(edge)) : 0.039 * abs(sin(bank)) + 0.013 * cos(bank),
        base = [s * (0.14 + spread), lift, s * 0.036 * e + lead],
        ankle = add(base, normal, 0.105),
        hip = add(H, rot(X, -0.16 * e), s * 0.105),
        knee =
          bank !== undefined
            ? cuffKnee(ankle, hip, normal, axis)
            : joint(ankle, hip, 0.43, 0.44, rot([s * 0.105, 0, 1], skiYaw)),
        shoulder = add(S, side, s * 0.182),
        wrist = add(
          add(add(shoulder, side, s * (0.202 + handOut)), rot(Z, shoulderYaw), 0.325 + handForward),
          Y,
          -0.362 + handLift,
        ),
        elbow = joint(shoulder, wrist, 0.295, 0.274, add([0, -0.75, 0], side, s * 0.6)),
        grip = add(wrist, side, 0.027 * s),
        poleEnd = [
          grip[0] + (0.19 + poleOut) * s,
          0.044,
          grip[2] - sqrt(1.155 ** 2 - (grip[1] - 0.044) ** 2 - (0.19 + poleOut) ** 2),
        ];
      legs.push({
        s,
        highlight,
        axis,
        skiYaw,
        bank,
        normal,
        base,
        ankle,
        hip,
        knee,
        shoulder,
        wrist,
        elbow,
        grip,
        poleEnd,
        tip: add(base, axis, 0.91),
        tail: add(base, axis, -0.73),
      });
    }
    if (legs[0].tip[0] >= legs[1].tip[0] || legs[0].tail[0] >= legs[1].tail[0])
      throw Error("Skis cross at frame " + frame);
    if (!legs.some((leg) => leg.highlight)) throw Error("No highlighted side at frame " + frame);
    const p = { heading, e, up, H, S, head, legs, side, forward, torso };
    for (const obj of [p, ...legs])
      for (const key in obj) {
        const point = obj[key];
        if (!Array.isArray(point) || key === "legs") continue;
        if (!point.every(Number.isFinite)) throw Error("Non-finite " + key + " at frame " + frame);
      }
    return p;
  }
  function layers(pair, mode) {
    return ["error", "good"]
      .filter((key) => mode === "both" || key === mode)
      .map((key) => {
        const wrong = key === "error";
        return {
          p: pair[key],
          wrong,
          stroke: wrong ? "#b91e3f" : "#00674d",
          light: wrong ? "#ff5a6d" : "#3ceba4",
          dash: wrong ? "none" : "8 5",
        };
      });
  }
  function routes(p, focus) {
    const marked = p.legs.filter((l) => l.highlight);
    const legs = marked.map((l) => [l.hip, l.knee, l.ankle]);
    switch (focus) {
      case "legs":
        return [...legs, p.legs.map((l) => l.hip)];
      case "body":
        return [[p.head, p.S, p.H], ...legs];
      case "shoulders":
        return [p.legs.map((l) => l.shoulder), [p.S, p.H], p.legs.map((l) => l.hip)];
      case "hands":
        return marked.flatMap((l) => [
          [l.shoulder, l.elbow, l.wrist],
          [l.wrist, l.poleEnd],
        ]);
      default:
        return [];
    }
  }
  const skiProfile = [
    [-0.73, 0.04, 0.014],
    [-0.69, 0.048, 0],
    [0, 0.039, 0],
    [0.74, 0.051, 0],
    [0.85, 0.054, 0.028],
    [0.91, 0.031, 0.07],
    [0.926, 0, 0.08],
  ];
  function skiShape(l, P) {
    const up = l.normal;
    const point = ([z, x, h], sign) =>
      P(add(add(add(l.base, cross(up, l.axis), sign * x), l.axis, z), up, h));
    return skiProfile.map((r) => point(r, 1)).concat([...skiProfile].reverse().map((r) => point(r, -1)));
  }
  const gradients = {
    sea: ["#5ae1cd", "#10a69d", "#00656a"],
    ink: ["#50617e", "#263750", "#0f1d34"],
    coal: ["#385067", "#15283f", "#081325"],
    ice: ["#ffffff", "#e2eff8", "#7f98b4"],
    glass: ["#ffea9a", "#ff9c30", "#d54b22"],
  };
  const defs = Object.entries(gradients)
    .map(
      ([id, c]) =>
        '<linearGradient id="' +
        id +
        '" x1="0" y1="0" x2="1" y2=".35">' +
        c.map((x, i) => '<stop offset="' + [0, 0.46, 1][i] + '" stop-color="' + x + '"/>').join("") +
        "</linearGradient>",
    )
    .join("");
  const colors = ["#30f0d0", "#ffab54"];
  function model(pair, mode, angle, bones) {
    const focus = pair.def.focus;
    const { H, S, head, legs, side, forward, torso, snow } = mode === "error" ? pair.error : pair.good;
    const A = angle * rad,
      tilt = 0.217,
      P = (p) => {
        let [x, y, z] = rot(p, A);
        return [
          250 + (focus === "skis" ? 22 * cos(A) ** 2 : 0) + 202 * x,
          397 - 202 * (y * cos(tilt) + z * sin(tilt)),
          z * cos(tilt) - y * sin(tilt),
        ];
      },
      pt = (p) =>
        p
          .slice(0, 2)
          .map((n) => n.toFixed(2))
          .join(","),
      parts = [],
      over = [],
      under = [];
    function poly(arr, fill, outline = "none", w = 1) {
      return (
        '<polygon points="' +
        arr.map(pt).join(" ") +
        '" fill="' +
        fill +
        '" stroke="' +
        outline +
        '" stroke-width="' +
        w +
        '" stroke-linejoin="round"/>'
      );
    }
    function line(arr, c, w, d = "") {
      return (
        '<polyline points="' +
        arr.map(pt).join(" ") +
        '" fill="none" stroke="' +
        c +
        '" stroke-width="' +
        w +
        '" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="' +
        (d || "none") +
        '"/>'
      );
    }
    function dot2(p, r, c, b = "none", w = 1) {
      return (
        '<circle cx="' +
        p[0] +
        '" cy="' +
        p[1] +
        '" r="' +
        r +
        '" fill="' +
        c +
        '" stroke="' +
        b +
        '" stroke-width="' +
        w +
        '"/>'
      );
    }
    function hull(arr) {
      arr.sort((a, b) => a[0] - b[0]);
      function half(a) {
        let h = [];
        for (let p of a) {
          while (h.length > 1) {
            let u = h.at(-2),
              v = h.at(-1);
            if ((v[0] - u[0]) * (p[1] - u[1]) > (v[1] - u[1]) * (p[0] - u[0])) break;
            h.pop();
          }
          h.push(p);
        }
        h.pop();
        return h;
      }
      return half(arr).concat(half(arr.reverse()));
    }
    function push(p, str, offset = 0) {
      parts.push([P(p)[2] + offset, str]);
    }
    function tube(a, b, r, t, fill, off = 0, outline = "#15294335") {
      let points = [];
      for (let [p, R] of [
        [P(a), 202 * r],
        [P(b), 202 * t],
      ])
        for (let j = 0; j < 24; j++)
          points.push([p[0] + R * cos((j * PI) / 12), p[1] + R * sin((j * PI) / 12)]);
      push(
        mix(a, b, 0.5),
        poly(hull(points), gradients[fill] ? "url(#" + fill + ")" : fill, outline, 0.8),
        off,
      );
    }
    // A swept elliptical shell keeps the jacket width, depth and orientation in 3D.
    function shell(o, u, v, w, rows, c, off = 0) {
      let arr = [];
      for (let [h, r, t] of rows)
        for (let i = 0; i < 32; i++) {
          let q = (i * PI) / 16;
          arr.push(P(add(add(add(o, u, h), v, r * cos(q)), w, t * sin(q))));
        }
      push(
        add(o, u, (rows.at(-1)[0] + rows[0][0]) * 0.5),
        poly(hull(arr), "url(#" + c + ")", "#1e3e562b"),
        off,
      );
    }
    const ground = [];
    for (let i = -8; i <= 8; i++)
      for (let k of [0, 1]) {
        const offset = snow && !k ? snow.travel % 0.28 : 0;
        const coord = i * 0.28 - offset;
        let pts = [-4, 4].map((j) => P(k ? [coord, 0, j] : [j, 0, coord]));
        ground.push(line(pts, "#bfd3de", 0.75));
      }
    if (snow) {
      for (const trace of snow.traces) {
        if (trace.length < 2) continue;
        const track = trace.map(P);
        ground.push(line(track, "#ffffff", 8), line(track, "#7ca5b9", 2));
      }
    }
    let ring = Array.from({ length: 101 }, (_, i) =>
      P([0.978 * cos((i * PI) / 50), 0, 0.978 * sin((i * PI) / 50)]),
    );
    ground.push(line(ring, "#9ab8cb", 1.2, "5 6"));
    for (let l of legs) {
      let { s, base, ankle, hip, knee, shoulder, wrist, elbow, tip, tail } = l;
      const up = l.normal,
        Z = l.axis,
        ski = (x, z, h = 0) => add(add(add(base, cross(up, Z), x), Z, z), up, h);
      const points = skiShape(l, P);
      under.push(
        line(
          [P(tail), P(tip)].map(([x, y]) => [x + 5, y + 4]),
          "#49658326",
          17,
        ),
      );
      under.push(
        poly(
          points.map(([x, y]) => [x, y + 3]),
          "#16293d",
          "#152840",
          1,
        ),
        poly(points, "#314662", "#142a43", 1.5),
      );
      for (let z of [-0.62, 0.65])
        under.push(
          poly(
            [
              [-0.044, z],
              [0.044, z + 0.04],
              [0.044, z + 0.13],
              [-0.044, z + 0.09],
            ].map(([x, z]) => P(ski(x, z, 0.005))),
            s < 0 ? "#25cbb6" : "#ff9744",
          ),
        );
      under.push('<g class="ski-axis">' + line([P(ski(0, -0.48)), P(ski(0, 0.58))], "#b1c5db", 1.5) + "</g>");
      if (focus === "skis" && l.highlight) {
        for (const { p, stroke, light, dash } of layers(pair, mode)) {
          const shape = skiShape(p.legs[s < 0 ? 0 : 1], P);
          under.push(
            '<polygon points="' +
              shape.map(pt).join(" ") +
              '" fill="' +
              light +
              '99" stroke="' +
              stroke +
              '" stroke-width="3.5" stroke-dasharray="' +
              dash +
              '"/>',
          );
        }
      }
      let boot = add(base, up, 0.062);
      tube(add(boot, Z, -0.085), add(boot, Z, 0.158), 0.062, 0.053, "coal", 0.004);
      tube(ankle, mix(ankle, knee, 0.297), 0.076, 0.083, "ice", -0.014);
      tube(mix(ankle, knee, 0.18), mix(ankle, knee, 0.188), 0.083, 0.083, "coal", -0.044);
      tube(mix(ankle, knee, 0.3), knee, 0.083, 0.081, "ink");
      tube(knee, hip, 0.081, 0.099, "ink");
      tube(knee, knee, 0.081, 0.081, "ink", -0.01);
      tube(shoulder, elbow, 0.079, 0.062, "sea");
      tube(elbow, wrist, 0.062, 0.051, "sea");
      tube(mix(elbow, wrist, 0.72), mix(elbow, wrist, 0.79), 0.055, 0.054, "ice", -0.02);
      tube(add(wrist, Y, 0.025), add(wrist, Y, -0.038), 0.057, 0.052, "coal", -0.045);
      const { grip, poleEnd: end } = l;
      let basket = mix(grip, end, 0.935);
      push(
        grip,
        line([P(grip), P(end)], "#344962", 2.6) +
          line([P(mix(grip, end, 0.09)), P(mix(grip, end, 0.36))], "#ff8d37", 3) +
          line([P(add(basket, X, -0.035)), P(add(basket, X, 0.035))], "#263851", 3),
        0.04,
      );
    }
    shell(
      H,
      torso,
      side,
      forward,
      [
        [-0.066, 0.145, 0.092],
        [0.02, 0.184, 0.128],
        [0.165, 0.153, 0.112],
      ],
      "ink",
      0.008,
    );
    shell(
      H,
      torso,
      side,
      forward,
      [
        [0.036, 0.173, 0.125],
        [0.22, 0.164, 0.119],
        [0.432, 0.213, 0.139],
        [0.509, 0.184, 0.114],
        [0.565, 0.092, 0.092],
      ],
      "sea",
    );
    shell(
      H,
      torso,
      side,
      forward,
      [
        [0.401, 0.213, 0.14],
        [0.5, 0.194, 0.123],
        [0.571, 0.093, 0.096],
      ],
      "ink",
      -0.099,
    );
    tube(S, head, 0.085, 0.082, "coal", 0.014);
    const face = Z,
      ear = X;
    shell(
      head,
      Y,
      ear,
      face,
      [
        [-0.117, 0.079, 0.094],
        [-0.04, 0.104, 0.117],
        [0.08, 0.094, 0.105],
      ],
      "coal",
      -0.04,
    );
    shell(
      head,
      Y,
      ear,
      face,
      [
        [-0.01, 0.116, 0.135],
        [0.062, 0.118, 0.131],
        [0.107, 0.09, 0.099],
        [0.134, 0.038, 0.049],
      ],
      "ice",
      -0.076,
    );
    let g = add(head, face, 0.105);
    tube(add(g, ear, -0.064), add(g, ear, 0.064), 0.049, 0.049, "glass", -0.024);
    for (let s of [-1, 1]) {
      let p = add(head, ear, s * 0.104);
      tube(add(p, Y, -0.046), add(p, Y, 0.006), 0.037, 0.038, "coal", -0.03);
    }
    if (focus === "skis") {
      // Red and green show the same leg from hip to binding, including the
      // near edge at the heel. Keep the unmarked ski and leg neutral.
      for (const { p, wrong, stroke, light, dash } of layers(pair, mode)) {
        for (const l of p.legs.filter((l) => l.highlight && l.bank !== undefined)) {
          const cuff = [l.knee, l.ankle, l.base].map(P);
          const edge = [-1, 1].map((k) => P(add(l.base, cross(l.normal, l.axis), k * 0.054)));
          if (mode === "both" && wrong) over.push(line(cuff, "#ff41572e", 16));
          if (mode === "both" && bones) over.push(line([P(l.hip), P(l.knee)], stroke, 3, dash));
          over.push(
            line(cuff, stroke, 6, dash),
            line(cuff, light, 3, dash),
            dot2(cuff[0], 4.5, light, stroke, 1.8),
            dot2(cuff[1], 3.8, light, stroke, 1.5),
            line(edge, stroke, 5.5),
            line(edge, light, 2.6),
          );
        }
      }
    }
    if (bones) {
      function bone(pts, c, w = 2.5) {
        let b = pts.map(P);
        over.push(line(b, "#07192c99", w + 2, "5 5"), line(b, c, w, "5 5"));
        for (let p of b) over.push(dot2(p, 3.9, c, "#10243e", 1.45));
      }
      bone([legs[0].hip, legs[1].hip], "white", 2);
      if (focus !== "body") bone([H, S, head], "white", 2);
      bone([legs[0].shoulder, legs[1].shoulder], "white", 2);
      for (let l of [...legs].sort((a, b) => P(b.knee)[2] - P(a.knee)[2])) {
        let c = colors[l.s < 0 ? 0 : 1];
        if (focus !== "hands" || !l.highlight) bone([l.shoulder, l.elbow, l.wrist], c, 2.2);
        if (focus === "skis" && l.highlight && l.bank !== undefined) bone([l.hip, l.knee], c, 2.5);
        else if (!["body", "legs"].includes(focus) || !l.highlight) bone([l.hip, l.knee, l.ankle], c, 3.1);
      }
    }
    for (const { p, wrong, stroke, light, dash } of layers(pair, mode)) {
      for (const path of routes(p, focus)) {
        const pts = path.map(P),
          shaft = focus === "hands" && pts.length === 2;
        if (wrong && mode === "both" && !shaft) over.push(line(pts, "#ff536639", 24));
        over.push(line(pts, stroke, shaft ? 5 : 8, dash), line(pts, light, shaft ? 2.5 : 4.5, dash));
        if (!shaft) for (const point of pts) over.push(dot2(point, 5, light, stroke, 2));
      }
    }
    return (
      "<defs>" +
      defs +
      '<linearGradient id="fade" x2="0" y2="1"><stop stop-color="white" stop-opacity="0"/><stop offset=".8" stop-color="white"/></linearGradient><mask id="ground"><rect y="283" width="500" height="187" fill="url(#fade)"/></mask></defs><g mask="url(#ground)">' +
      ground.join("") +
      "</g>" +
      under.join("") +
      parts
        .sort((a, b) => b[0] - a[0])
        .map((p) => p[1])
        .join("") +
      over.join("")
    );
  }

  // Orthographic detail from the same anchors. Overlay layers share a scale.
  function inset(pair, mode, small, angle = 0) {
    const focus = pair.def.focus,
      lateral = ["legs", "body"].includes(focus);
    const settings = {
      legs: ["腿部侧视", 300, 0.55],
      body: ["躯干侧视", 190, 0.89],
      hands: ["双手俯视", 234, 0.21],
      skis: ["板向俯视", 190, 0.09],
      shoulders: ["肩髋俯视", 350, 0.08],
    };
    const [title, scale, center] = settings[focus];
    const project = ([x, y, z]) =>
      lateral ? [(z + 0.03) * scale, (center - y) * scale] : [x * scale, (center - z) * scale];
    const curve = (arr, stroke, width, dash = "none") =>
      '<polyline points="' +
      arr.map((p) => project(p).join(",")).join(" ") +
      '" fill="none" stroke="' +
      stroke +
      '" stroke-width="' +
      width +
      '" stroke-dasharray="' +
      dash +
      '" stroke-linejoin="round" stroke-linecap="round"/>';
    function circle(point, r, c) {
      const [x, y] = project(point);
      return (
        '<circle cx="' +
        x +
        '" cy="' +
        y +
        '" r="' +
        r +
        '" fill="white" stroke="' +
        c +
        '" stroke-width="4"/>'
      );
    }
    let content = lateral
      ? curve(
          [
            [0, 0, -0.28],
            [0, 0, 0.29],
            [0, 0.03, 0.33],
          ],
          "#597488",
          8,
        )
      : "";
    for (const { p, stroke, light, dash } of layers(pair, mode)) {
      if (focus === "skis") {
        for (const l of p.legs) {
          const [x, y] = project(l.base);
          const points = skiShape(l, project)
            .map((q) => q.join(","))
            .join(" ");
          content +=
            '<polygon points="' +
            points +
            '" stroke="' +
            (l.highlight ? stroke : "#344a60") +
            '" stroke-width="4" stroke-dasharray="' +
            (l.highlight ? dash : "none") +
            '" fill="' +
            (l.highlight ? light + "80" : "#637b91") +
            '"/>';
          content +=
            '<rect x="-11" y="-30" width="22" height="54" rx="6" transform="translate(' +
            x +
            " " +
            y +
            ") rotate(" +
            Math.atan2(l.axis[0], l.axis[2]) / rad +
            ')" fill="#192f43" stroke="white" stroke-width="2"/>';
        }
      } else {
        const l =
          p.legs.find((l) => l.highlight && l.s === pair.context.side) || p.legs.find((l) => l.highlight);
        let lines = routes(p, focus);
        if (lateral)
          lines = [focus === "legs" ? [l.hip, l.knee, l.ankle] : [p.head, p.S, p.H, l.knee, l.ankle]];
        if (focus === "hands") {
          content +=
            curve(
              p.legs.map((a) => a.shoulder),
              "#687e90",
              7,
            ) + circle(p.head, 20, "#526c80");
          for (const arm of p.legs)
            if (!arm.highlight) content += curve([arm.shoulder, arm.elbow, arm.wrist], "#637b91", 7);
          lines = lines.filter((path) => path.length === 3);
        }
        for (const route of lines)
          content += curve(route, stroke, 8, dash) + route.map((q) => circle(q, 8, stroke)).join("");
      }
    }
    if (!small)
      return '<g transform="translate(250 235) rotate(' + angle + ') scale(.92)">' + content + "</g>";
    const ratio = focus === "hands" ? 0.34 : focus === "skis" ? 0.49 : focus === "shoulders" ? 0.58 : 0.53;
    return (
      '<g transform="translate(8 38)"><rect width="124" height="230" rx="14" fill="#ffffffeb" stroke="#bdcfd8"/><text x="62" y="27" text-anchor="middle" font-size="19" font-weight="600" fill="#24435a">' +
      title +
      '</text><g transform="translate(62 135) scale(' +
      ratio +
      ')">' +
      content +
      "</g></g>"
    );
  }
  return { register, lesson, model, inset };
})();
