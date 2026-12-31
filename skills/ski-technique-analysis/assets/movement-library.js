// Examples use relative times and the skier's own left (-1) and right (+1).
// Motion returns targets in the local ski frame. The engine solves the joints.
Ski3D.register("ski_lag", {
  title: "双板换向",
  focus: "skis",
  error: "单板滞后",
  correct: "同步换向",
  cue: "俯视板尾。早转的一块板先进入新方向，另一块随后跟上。参考动作中两板同步。",
  motion({ bad, intensity, side, turn, progress }) {
    // Rotate the lagging ski about the boot. Keep the two tips clear.
    // Cross the skis' centre line during transition, not at the apex of a turn.
    return {
      lean: turn * (progress - 0.5) * 0.85,
      leg: (s) => ({
        skiYaw: bad && s === side ? -s * 0.181 * intensity : 0,
        highlight: s === side,
      }),
    };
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
