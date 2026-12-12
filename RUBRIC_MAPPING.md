# Rubric → implementation → self-check → evidence

Maps every scoring point in `task.md` §2 to the concrete script/rule that
implements it, the self-check that verifies it, and the deliverable that proves
it. Entries marked **boundary** are scored by the platform's base-agent vs
skill-agent comparison at run time; this Skill supplies the evidence that
comparison needs.

## 1. 实际效果 (40)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 任务完成度 15 — 读材料→定实体关系→定布局图例→出源文件导出件 | `SKILL.md` Step 0–6（Step 6 = source-preserving edit 改标签重导出）+ `run_case.py` 一键闭环 | `run_selfcheck` 全部项 | `figure.svg/pdf/png` + `result.json` + `*_spec.json` 复跑 |
| 结果正确性 15 — 实体类型/箭头语义/方向/数据编码与来源一致 | `ENTITY_TYPES`(形状)、`RELATION_TYPES`(端点/线型)、`COMPARTMENT_ORDER`(层级)、`references/*`；图表路径 `render_bar_chart` 读回渲染柱高比对源值 + 显著性标注带来源 | `entity_types_valid`、`relation_types_valid`、`arrow_matches_relation`、`entities_in_compartment`、`gene_protein_disambiguated`、`bar_heights_match_source`、`significance_has_source`、`entity_types_distinguished`(warn)、`relation_types_distinguished`(warn) | `*_glyph_map.json`(每个图元带 source quote + 渲染编码) |
| 结果完整性 5 — 实体/关系/分支反馈环/图例项/导出格式齐备 | `entities`/`relations` 模型；自动图例；SVG+PDF+PNG 三件套；`outputs` 记录尺寸(dimensions_px)/分辨率(dpi)/色彩(RGB)/字体(embedded) | `entities_present`、`relations_present`、`checkpoints`(六类) | `result.json.checkpoints` + `outputs` 元数据 |
| 结果可核验性 5 — 实体清单/边清单/图例依据/版本/导出参数可复核 | 图元↔源映射；`<name>_spec.json` 保存；`tool_version`；`run_case.py` 计算输入材料 `source_versions`(sha256) | `glyphs_have_source`、`entities_have_source`、`relations_have_source` | `result.json.source_versions` + `*_spec.json`(原样复跑) + `*_glyph_map.json` |

## 2. 使用增益 (25)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 质量增益 15 — 图稿质量稳定提升 | **boundary**：语义形状/箭头/区室约束 + 强制 source + 真预览提升基线 | 对照跑分由平台记录 | trace + 同 `pathwaylib` 同输入复跑 |
| 效率增益 5 — 耗时/改图/重画轮次下降 | **boundary**：`run_case.py` 一条命令；语义表避免手工画箭头 | — | `run_case.py` + `references/*` 复用 |
| 增益可验证性 5 — 同输入对照 | `result.schema` 强制 `sources`(hash)、`tool_version`、导出参数 | `result.json` 含上述字段 | `result.json` 逐字段复现 |

## 3. 创新增益 (15)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 新增能力 5 — 机制文字→图元结构化映射、箭头语义判定、区室约束布局、图例一致性、可编辑源自动生成 | `ENTITY_TYPES`/`RELATION_TYPES`/`COMPARTMENT_ORDER` 语义表；`render_diagram` 形状/箭头/区室/自动图例（含数据编码条目）；`render_bar_chart`/`render_line_chart`（误差棒+显著性，柱高回读）；`references/extraction-example.md` 逐句抽取示例 | `arrow_matches_relation`、`entities_in_compartment`、`legend_present`、`data_encoding_declared`、`svg_has_text`、`bar_heights_match_source`、`significance_has_source` | `*_glyph_map.json` + `*.svg`(文本可编辑) |
| 方法改进 5 — 实体消歧、相互作用判定、布局、图例、导出校验 | `references/*` 规则化 + `figure_spec`(JSON) 唯一作图接口 + `run_selfcheck` 程序化 | `run_selfcheck` 全部项 | `references/*` + `spec.json` |
| 创新证据 5 — 相对已有方案的边界与价值 | `README.md` Provenance and limits；本表 | — | 文档 |

## 4. 可靠体验 (10)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 调用与易用性 3 — 正确触发、按说明出图 | `SKILL.md` Fast path + `examples/README.md` | 示例可复跑 | 示例 |
| 运行稳定性 4 — 线性/分支/反馈环/多区室稳定 | `layout` 按区室分层；`render_diagram` 无状态、可重复（`svg.hashsalt` 固定 id）；`find_cjk_font` 回退 | `run_selfcheck`(含空图/空值) | 本地验证：多区室机制图 + 图表 + CJK 全通过；同 spec 复跑 PNG/glyph map 逐字节一致 |
| 异常处理 3 — 缺方向/同名歧义/数据矛盾/字体缺失/导出失败/过密 | `SKILL.md` Error handling；`relations_have_direction`、`gene_protein_disambiguated`（同名基因与蛋白）、`entity_types_valid` 抓语义错误；`inferred` 机制标记未知；`find_cjk_font` 回退；过密=网格布局展开 + LLM 打开 PNG 目检 | `relations_have_direction`、`gene_protein_disambiguated`、`png_not_blank`、`svg_has_text` | `result.json.limitations` 如实记录 |

## 5. 生态贡献 (10)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 文档完整性 3 — 说明/依赖/配置/示例/范围限制 | `README.md` + `SKILL.md` + `references/*` | — | 文档 |
| 资源可复用性 4 — 脚本/语义表/布局模板/校验脚本可复用 | `pathwaylib.py`、`references/*`、`style_default.json`、`verification.md`、`result.schema.md`、`examples/cases/`(题集) | — | 上述文件均可独立复用 |
| 分享推广价值 3 — 机制图案例/规范/经验 | `examples/README.md` + 实体/关系/区室/图例四套规范 | — | 文档与规范 |

## 明确边界（不假装覆盖）

- **实体/关系抽取本身**由 LLM 判断完成（Skill 用 `references/*` 引导），本 Skill 只编码语义语法并校验一致性；统计分析与实验设计不在范围。
- **质量/效率增益的最终数值**由平台对照得出；本 Skill 通过 `source`/`tool_version`/`spec` 记录使对照可行。
- **真实案例输入隐藏**；本地验证用合成示例，标注为示例，不冒充正式结果。
