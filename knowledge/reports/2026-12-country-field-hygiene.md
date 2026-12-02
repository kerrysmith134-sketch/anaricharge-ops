# 国家级字段的卫生问题：D1 里是 `'Sénégal '`（带尾空格）

## 一、事实
D1 `submissions.payload` 的实际取值：
```
Uruguay
"Sénégal "      ← 末尾有一个空格
```
`country` 在表单里是**自由文本 `<input>`**（不是下拉），所以：
- 大小写不统一（`uzbekistan` / `Uzbekistan`）
- 别名不统一（`UZ` / `Uzbekistan` / `Uzbekistan `）
- **首尾空格**（实测 Sénégal 带空格）

## 二、当前是否已经出错
| 消费方 | 处理方式 | 是否安全 |
|---|---|---|
| `lead_lifecycle.py` | `pick_ci()` 内部 `.strip()` | ✅ 安全 |
| `inquiry_digest.py` | 直接打印 payload | 只影响显示 |
| `crm_hygiene.py` | 只做 `bool()` 判空 | ✅ 安全（不比较） |
| 我们自己的临时分析 | 手写 `re` 取值 | ⚠️ **容易忘 strip** |

**目前没有已发生的错误**，但今天我做分析时就写过不 strip 的正则。

## 三、风险在哪
任何「按国家聚合/比较」的动作会分裂：
```
Sénégal   → 1
Sénégal␣  → 1     ← 同一个国家被算成两个
```
若未来按国家看询盘分布、按市场匹配 ICP（`--market`），会得出错误结论。

## 四、正确做法（写进方法论）
| 场景 | 做法 |
|---|---|
| 读国家字段 | 一律 `.strip()`；比较前统一 `casefold()` |
| 按国家聚合 | 先建别名表（`UZ`→`Uzbekistan`、`TZ`→`Tanzania`…），再 group |
| 写回（Brevo/D1） | 保留用户原值，但额外存一个归一化字段 |
| 判定 ICP 市场 | 用归一化后的值比较，不用原始串 |

## 五、建议的后续动作（都需要改代码，冻结期不做）
1. `lead_lifecycle.py` 增加 `country_norm` 字段（只加不改）
2. 建 `ops/country-aliases.json`（ISO 名 + 常见写法）
3. 报告脚本统一走 `country_norm`

## 六、边界
- 目前只有 2 条询盘，样本不足以验证别名表覆盖面
- 未检查 Brevo 侧存的 country 格式（需要用 API 查一条联系人）
