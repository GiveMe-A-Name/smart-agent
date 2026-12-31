// Examples use relative times and the skier's own left (-1) and right (+1).
// Motion returns targets in the local ski frame. The engine solves the joints.
// Times are in seconds. A short segment may pass through flat between frames.
function edgeTimes({ comparison: c, times }) {
  const [a, m, b] = c.timing.map((i) => times[i]);
  const [flat, late] = c.flatFrames?.map((i) => times[i]) ?? [m - (m - a) * 0.25, m + (b - m) * 0.3];
  return [a, flat, m, late, b];
}

// Monotone cubic interpolation of the five increasing keys. The two poses
// have a common slope at the peak. Limit it for unevenly spaced timestamps.
function edgeCurve(t, knots, values) {
  if (t <= knots[0]) return values[0];
  if (t >= knots[4]) return values[4];
  const i = knots.findIndex((x) => x > t) - 1;
  const d = (j) => (values[j + 1] - values[j]) / (knots[j + 1] - knots[j]);
  function slope(j) {
    if (j === 0 || j === 4) return 0;
    if (j === 2) return Math.min(4 / (knots[3] - knots[2]), 10 / (knots[2] - knots[1]));
    return 2 / (1 / d(j - 1) + 1 / d(j));
  }
  const w = knots[i + 1] - knots[i],
    u = (t - knots[i]) / w;
  return (
    values[i] +
    (values[i + 1] - values[i]) * u * u * (3 - 2 * u) +
    w * u * (1 - u) * ((1 - u) * slope(i) - u * slope(i + 1))
  );
}

Ski3D.register("ski_lag", {
  title: "双板换向",
  focus: "skis",
  error: "换刃偏晚",
  correct: "同步换刃",
  cue: "先看小腿和靴筒的倾斜，再看俯视图里板尾如何向外张开、回到平行。",
  speed: 5.4, // Illustrative travel in m/s, never inferred from the recording.
  motion(ctx) {
    const { times, frame, progress, peak, bad, side, turn, intensity } = ctx;
    // Older clips could request a wedge outside a parallel turn. Keep that
    // board-direction illustration without inferring an inside-ski release.
    if (side !== turn)
      return {
        lean: turn * (progress - 0.5) * 0.85,
        leg: (s) => ({ skiYaw: bad && s === side ? -s * 0.181 * intensity : 0, highlight: s === side }),
      };
    const knots = edgeTimes(ctx);
    const curve = (values) => ((turn * Math.PI) / 180) * edgeCurve(times[frame], knots, values);
    // Roll and steering have separate keys. This is one possible sequence,
    // not a formula for recovering edge angles from the ski directions.
    const bank = curve([-17, 0, 10, 14, 19]);
    const insideBank = curve([-17, -10, -5, 0, 19]);
    const direction = curve([-11, -1, 6.5, 10, 13]);
    const insideDirection = curve([-11, -8, -4, 0.5, 13]);
    return {
      heading: direction + ((turn * Math.PI) / 180) * 13 * (progress - peak),
      lean: bank / 0.41,
      leg(s) {
        const late = bad && s === side;
        return {
          bank: late ? insideBank : bank,
          skiYaw: late ? insideDirection - direction : 0,
          spread: 0.024,
          highlight: s === side,
        };
      },
    };
  },
  explain(ctx, mode) {
    if (ctx.side !== ctx.turn)
      return { error: "单板滞后", correct: "同步换向", cue: "俯视板尾，比较两板朝向的先后。" };
    const side = ctx.side < 0 ? "左" : "右",
      other = ctx.side < 0 ? "右" : "左";
    const [a, flat, , late, b] = edgeTimes(ctx),
      t = ctx.times[ctx.frame];
    const caption =
      ctx.comparison.evidence === "example"
        ? "教学反例。红色只为说明区别，不代表原片中有这个问题。"
        : "左图观察板向。右图演示一种可能的换刃时序，刃角和时差均为示意。";
    if (mode === "good")
      return {
        caption,
        cue: "以双板前进方向为准。两板协调换刃，板尾保持自然间距。",
        guide:
          t < flat
            ? "两只雪靴逐渐回正，旧刃慢慢松开。"
            : t === flat
              ? "两块板一起经过平板，方向仍然平行。"
              : "两板向" + side + "立起新刃，观察小腿倾斜与板尾间距。",
      };
    let guide;
    if (t <= a) guide = "先看两板同向时的板尾间距。接下来观察" + side + "脚松开旧刃的时机。";
    else if (t < flat) guide = "反例中" + side + "腿回正稍迟，" + other + "板已开始转向，两板逐渐出现夹角。";
    else if (t === flat)
      guide = "参考动作中两板已经放平。反例中" + side + "板还保留着旧刃，板尾逐渐向外张开。";
    else if (t < late)
      guide =
        "反例中" +
        other +
        "板已经换上新刃，" +
        side +
        "板还在旧刃上。" +
        (mode === "both" ? "比较俯视图里红色和绿色的" + side + "板尾。" : "看两板怎样形成前窄后宽的夹角。");
    else if (t === late) guide = "反例中" + side + "板这时才放平，板尖开始跟上另一块板。";
    else if (t < b) guide = side + "板换上新刃，板尾向回收，两板重新接近平行。";
    else guide = "两板都已进入" + side + "弯，重新同向。双脚仍有自然间距。";
    return { guide, caption };
  },
});

Ski3D.register("hips_back", {
  title: "髋与雪靴",
  focus: "body",
  error: "髋部后移",
  correct: "髋膝配合",
  cue: "侧图中板尖朝右。以靴子为起点，观察髋部后移时小腿如何变得更直。单凭背面不能判断脚底压力。",
  motion({ bad, intensity }) {
    // Hold the foot anchors and torso pitch fixed. Flex slightly as the
    // pelvis moves back to keep both legs within their reach.
    const amount = bad ? intensity : 0;
    return { hipForward: -0.165 * amount, hipLift: -0.032 * amount };
  },
});

Ski3D.register("hand_swing", {
  title: "握点与杖杆",
  focus: "hands",
  error: "手向外后甩",
  correct: "握点靠前",
  cue: "俯视小图上方是前方。先看握点相对肩的位置，再看杖杆，杖尖的摆幅不能代替手的位移。",
  motion({ bad, intensity, side }) {
    return {
      leg(s) {
        // Move only this grip. A rigid pole follows the hand, not vice versa.
        const swing = bad && s === side ? intensity : 0;
        return {
          highlight: s === side,
          handOut: 0.19 * swing,
          handForward: -0.34 * swing,
          handLift: 0.09 * swing,
          poleOut: 0.15 * swing,
        };
      },
    };
  },
});
