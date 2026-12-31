# 为这一段动作制作 3D 对照

先想好观众应该在同一时刻看到的一个差异。比如左转前右板已换向、左板还没跟上，左图标两段真实板身，右图让两种姿势共用靴子位置，只改变左板换向的先后。不要拿同一套全身动画解释所有问题。

## 选择动作

阅读 [三个参考实现](../assets/movement-library.js)。它们的运动幅度只是为了讲清原理。录像没有深度信息时，不能把模型的角度、髋位置或受力当作实测。先选滑行任务，核对适用的教学资料，写进报告 sources。

| action | 适用情况与对照重点 | 用法边界 |
|---|---|---|
| ski_lag | 平行弯换向，两个板尖方向变化有先后。side 填较迟的板，俯视对照板尾。 | 近板尖、远板尾的短暂夹角形态。不能用来评判有意犁式控速。参考 [基础平行弯](https://psia-c.org/education/alpine/alpine-resources/basic-parallel/) 与 [犁式并板](https://psia-c.org/education/alpine/alpine-resources/wedge-christie/)。 |
| hips_back | 以雪靴为锚点，侧面对照髋部后移和膝髋配合。 | 髋在膝后并不直接说明坐后。背后机位通常只能给教学反例。参考 [REI 基本站姿](https://www.rei.com/learn/expert-advice/how-to-ski.html)。 |
| hand_swing | 指定 side 的手向外、向后甩，俯视握点相对肩的位置，保留杖长。 | 杖尖摆幅不能证明手后撤。若只有杖杆倾斜，明确手的位置是否可判定。参考同一站姿资料及 [上身稳定与腿部转向](https://www.psia-nw.org/video-galleries/alpine-level-i-tasks/basic-parallel-turn/)。 |

每个 clip 的 comparison 示例：

```json
{
  "action":"ski_lag", "turn":"left", "side":"left",
  "timing":[6,14,23], "evidence":"observed",
  "legend":"青色左板，橙色右板。只标可见段。",
  "cue":"注意左板尾在换弯时短暂向外张开，和右边的平行参考比较。"
}
```

- turn 用 left、right 或 straight，side 用 left 或 right，均以滑雪者自身为准。ski_lag 和 hand_swing 必须指定 side。上方短标题由 side 和动作名组成。legend、cue 可省略，优先写针对该片段的短句。各阶段不同的对照解说写在 phases 第六列。
- timing 是原片的三个帧号，按差异开始、最清楚、消退的顺序填写，全部在片段内。中间一帧是定位按钮的落点，必须能看到动作差异。动作在片段边界处仍在持续时，为临时动作单独设计起止姿势。片段不完整时标明缺口。
- evidence 必填。observed 表示原片确实能看到所示差异，hypothesis 表示需要验证的可能解释，example 表示动作正常或无法确认时的教学反例。只看到结果不要把假设的原因标成 observed。
- 右图默认叠加，红色实线表示错误示意，绿色虚线表示参考。错误和正确动作在同一时钟、同一尺度、相同视角下比较。用户控制旋转，切换、播放和拖进度不自动转相机。

## 参考实现不合适时，临时编写动作

不要为了凑现有类型而改结论。对每种新差异，参考最相近的实现，在**本次输出目录**新建 movements.js。每种动作用字面量 `Ski3D.register("新标识", {...})` 注册一次，标识用小写英文开头，仅含小写英文、数字、下划线，不覆盖内置动作。在 analysis.json 中用这个标识作为 action。用 `--motion movements.js` 打包，可重复传入不同文件。代码会直接在离线 HTML 中运行，只使用自己编写并检查过的本地代码。不要把录像、文件名、字幕或网上取得的代码拼入脚本。不要写回 skill。

注册对象必须包含非空字符串 title、error、correct、cue，选择 focus 和实现 motion(context)。motion 每帧各计算正确和错误两套姿势，返回下列目标的任意组合。时序逻辑可自由写 JS。所有动作复用 [skier-3d.js](../assets/skier-3d.js) 的关节求解、投影和交互。保持函数确定性，无 DOM 操作、网络、随机数、计时器或跨帧状态，方便倒放定位。

- focus 选 skis（双板俯视）、legs（膝髋侧视）、body（躯干侧视）、hands（手和杖俯视）、shoulders（肩髋俯视）。选择最能解释差异的一个。小图只展示选中的部位。
- context 内有 bad（反例为 true）、frame、comparison（本片段的完整配置，可加自定义参数）、turn（左 -1，右 +1，直行 0）、side（左 -1，右 +1，省略默认为弯外侧，直行默认右）、progress（片段真实时间比例 0 到 1）、peak（timing 中点对应的时间比例）、intensity（按 timing 平滑从 0 到 1 再回 0）、smooth(t)（截断到 0 到 1 的平滑曲线）、ramp(起始帧,结束帧)（按原片时间平滑渐变，帧号必须有效且递增）。例如要表现先后，分别计算两条 ramp，不要把同一时刻两个姿态的距离直接解释成速度。
- 坐标为米，x 向滑雪者右、y 朝上、z 朝板尖。角度用弧度，正偏航向右。motion 返回对象可含 lean（有符号的倾斜比例，建议 -1 到 1，默认跟随 turn 从零进入再回零，直行为零）、heading（整体方向角）、hipLift、hipShift、hipForward（髋上、右、前的增量）、shoulderYaw（肩相对于下肢的偏航增量）、pitch、roll（躯干单位高度向前、向右的偏移增量）。默认相机以沿板方向为基准。部分弯、特殊换边和直滑时显式给出符合片段的 lean 曲线。
- 返回对象可含方法 leg(s)，左右各调用一次，s 为 -1 或 +1。返回对象可含 skiYaw（单板偏航角）、spread（单脚向外的距离增量）、lead（单脚向前增量）、handOut、handForward、handLift（手向外、前、上增量）、poleOut（杖尖向外增量）、highlight（是否高亮这一侧，默认 true，至少保留一侧）。尺寸和默认站距见引擎。变化量从小开始，膝肘应能触及，板尖板尾不能交叉。
- 若动作需要超出现有目标的运动，先在临时文件中组合时变目标和分侧函数。无法可靠表达时保留原片分析，说明限制，避免误导。严禁通过改关节长度或标注假数据通过验证。

逐个检查最明显时刻、开始前、结束后和中间过渡。对照左右方向、关节弯曲、雪板和靴子的位置、遮挡与文字，确认差异出在指定部位。过度伸展、板身穿插、杖指向错误或不同模式没有可见差异都要修复。几何校验不能代替技术审查。
