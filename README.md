# gaokao-application-planner

一个用于高考志愿“冲、稳、保”分析的 Agent Skill。它面向中国大陆普通高考本科志愿填报场景，帮助 Agent 按照考生档案、近年录取位次、院校专业组、具体专业、体检限制、学费预算和地区偏好，形成可核验、可复用、可继续维护的志愿分析流程。

> 这不是录取预测软件，也不是官方填报系统。它的核心价值是：让 Agent 少拍脑袋、多看数据，先过滤硬约束，再谈冲稳保。

[安装](#安装) · [怎么用](#怎么用) · [配置说明](#配置说明) · [数据格式](#数据格式) · [脚本命令](#脚本命令) · [测试](#测试) · [许可证](#许可证)

---

## 适合什么场景

这个 Skill 适合以下任务：

- 已经有几个意向院校，想判断能不能报、属于冲还是稳。
- 只有分数和位次，想先筛一批候选学校、专业组和专业。
- 想按“位次优先”而不是只按分数分析近三年录取趋势。
- 想检查专业组内调剂风险：有没有不接受的专业、体检受限专业、高收费专业、异地校区或联合培养。
- 想把志愿方案整理成可复制到志愿草表里的排序。
- 想让 Agent 在数据不足时明确说“不确定”，而不是编一个看起来很准的结论。

不适合以下任务：

- 直接替代省教育考试院正式填报系统。
- 在没有任何来源数据时生成“必中方案”。
- 用单一年份数据给出绝对录取概率。
- 自动爬取所有省份和学校的实时数据。本仓库脚本只处理本地已保存的数据。

---

## 安装

### 方式一：放到 Codex Skills 目录

把本仓库克隆到 Codex 的 Skills 目录：

```bash
git clone https://github.com/bzsjmz/gaokao-application-planner ~/.codex/skills/gaokao-application-planner
```

在 Windows PowerShell 中可以使用：

```powershell
git clone https://github.com/bzsjmz/gaokao-application-planner $env:USERPROFILE\.codex\skills\gaokao-application-planner
```

之后在对话里直接说：

```text
用 gaokao-application-planner 帮我分析河南 2026 物理类本科批志愿。
```

或者说：

```text
我有 560 分，位次 80858，想看郑州、洛阳、武汉的公办本科计算机类，帮我做冲稳保。
```

Agent 看到高考志愿、冲稳保、院校专业组、位次分析等任务时，就应触发这个 Skill。

### 方式二：作为普通资料使用

如果你的运行环境不支持自动加载 Skill，也可以把 `SKILL.md` 作为规则文档给 Agent，让它按里面的流程工作。

---

## 怎么用

### 第一步：编辑考生档案

打开 `config/student_profile.yaml`，填写你已确认的信息。没有确认的字段保持 `null` 或空列表，不要为了好看乱填。

示例：

```yaml
exam:
  year: 2026
  province: 河南
  score: 560
  rank: 80858
  batch: 本科批
  subject_type: 物理类
  selected_subjects: [物理, 化学, 生物]

preferences:
  preferred_majors: [软件工程, 计算机科学与技术, 网络工程]
  rejected_majors: [化学, 化工, 护理学, 农学]
  preferred_cities: [郑州, 洛阳, 武汉]
  preferred_university_types: [公办本科]

constraints:
  tuition_budget_per_year: 15000
  accept_sino_foreign_programs: false
  accept_private_universities: false
  accept_joint_training: false
  accept_remote_campus: false
  accept_professional_adjustment: true
  color_vision_status: 轻度色弱
  physical_exam_restrictions: [近视, 有疤痕]
```

### 第二步：准备录取数据

把你查到的学校、专业组、专业录取数据保存成 JSON。可以参考：

```text
data/examples/admission_records.sample.json
```

每条数据尽量写清楚：

- 院校名称。
- 专业组。
- 目标专业。
- 招生类型：普通类、中外合作、地方专项等。
- 校区。
- 学费。
- 选科和体检要求。
- 近三年分数、位次、招生计划。
- 来源标题、链接、可信度。

重点：院校最低位次、专业组最低位次、具体专业最低位次不能混用。

### 第三步：让 Agent 分析

#### 模式 A：已有意向院校

```text
请用 gaokao-application-planner 分析下面几个志愿：
1. 某某大学 物理类 03 专业组 软件工程
2. 某某学院 物理类 05 专业组 网络工程

请读取我的 student_profile.yaml，结合我提供的 admission_records.json，
按近三年位次、专业组调剂风险、体检限制和学费预算，判断冲稳保并给排序。
```

#### 模式 B：没有意向院校

```text
我还没有目标学校。请根据我的考生档案，先筛河南/湖北方向的公办本科，
重点看计算机、软件、网络、安全、物联网相关专业，
排除体检受限、学费超预算、中外合作和不接受城市，
最后给一个冲稳保候选池。
```

#### 数据不足时

```text
我只有学校名单，还没查到专业录取位次。请先告诉我哪些数据必须补，
哪些结论现在只能粗判，不要编概率。
```

---

## 配置说明

### `config/student_profile.yaml`

考生档案。每次正式分析前都应先读取。它保存省份、年份、分数、位次、选科、专业偏好、地区偏好、学费预算、体检限制和风险偏好。

### `config/scoring.yaml`

排序权重。默认强调录取匹配、专业匹配和调剂安全：

```yaml
weights:
  admission_match: 0.35
  major_match: 0.25
  university_match: 0.12
  region_match: 0.08
  tuition_match: 0.06
  campus_match: 0.04
  adjustment_safety: 0.06
  data_confidence: 0.04
```

分数只用于辅助排序，不能替代文字分析。

### `config/source_priority.yaml`

数据源优先级。省考试院、院校招生网、官方招生章程优先；掌上高考、中国教育在线等作为辅助；媒体、自媒体和论坛只能作为线索。

### `config/risk_ratio.yaml`

默认冲稳保比例：

```yaml
risk_ratio:
  reach: 0.15
  target: 0.55
  safety: 0.30
```

这个比例是志愿数量分配，不是录取概率。

---

## 数据格式

录取记录的核心结构如下：

```json
{
  "university": "示例理工大学",
  "group": "物理类 03 专业组",
  "major": "软件工程",
  "admission_type": "普通类",
  "campus": "主校区",
  "tuition": 12000,
  "requirements": {
    "subjects": ["物理", "化学"],
    "physical_exam": ["色弱不宜就读"],
    "foreign_language": null
  },
  "risk_flags": {
    "sino_foreign": false,
    "high_tuition": false,
    "joint_training": false,
    "remote_campus": false,
    "special_plan": false
  },
  "history": [
    {
      "year": 2023,
      "score": 535,
      "rank": 90000,
      "enrollment_plan": 60,
      "data_level": "major",
      "source": {
        "title": "示例理工大学2023年录取统计",
        "url": "https://example.edu.cn/admission/2023",
        "publisher": "院校本科招生网"
      },
      "confidence": "A"
    }
  ]
}
```

`data_level` 用来防止混用数据：

- `university`：院校最低投档数据。
- `group`：院校专业组投档数据。
- `major`：具体专业录取数据。

分析具体专业时，优先使用 `major`。如果只有 `university` 或 `group`，必须降低结论精度。

---

## 脚本命令

这些脚本都只处理本地数据，不访问网络。

### 校验录取数据

```bash
python scripts/validate_admission_data.py --schema schemas/admission_record.schema.json --input data/examples/admission_records.sample.json
```

### 规范化位次数据

```bash
python scripts/normalize_rank_data.py --input data/examples/admission_records.sample.json --output reports/normalized.json
```

会按年份排序、把可转成数字的位次转成整数，并输出基础统计。

### 计算风险等级

```bash
python scripts/calculate_risk_level.py --profile config/student_profile.yaml --records data/examples/admission_records.sample.json
```

输出每个候选项的 `冲 / 稳 / 保 / 强保 / 信息不足`、调剂风险和排序辅助分。

### 检测数据冲突

```bash
python scripts/detect_data_conflicts.py --records data/examples/admission_records.sample.json
```

用于检查同一年同一院校/专业组/专业是否存在多个不一致位次、混用数据层级或可信度不足。

### 生成 Markdown 报告

```bash
python scripts/generate_report.py --profile config/student_profile.yaml --records data/examples/admission_records.sample.json --output reports/shortlist.md
```

报告会写入 `reports/shortlist.md`。

---

## 测试

运行：

```bash
python -m unittest discover -s tests
```

测试重点：

- 位次数字越小，排名越高。
- 学校最低线、专业组最低线、具体专业线不得混用。
- 体检限制和学费预算会影响筛选。
- 修改冲稳保比例后，排序和分组分配可调整。
- 数据缺失或来源冲突时，结论要降级，不能假装精确。

---

## 仓库结构

```text
gaokao-application-planner/
├── SKILL.md
├── README.md
├── LICENSE
├── config/
│   ├── student_profile.yaml
│   ├── scoring.yaml
│   ├── source_priority.yaml
│   └── risk_ratio.yaml
├── data/
│   ├── README.md
│   └── examples/
│       └── admission_records.sample.json
├── evals/
│   └── evals.json
├── schemas/
│   ├── student_profile.schema.json
│   ├── admission_record.schema.json
│   └── recommendation.schema.json
├── scripts/
│   ├── gaokao_core.py
│   ├── normalize_rank_data.py
│   ├── validate_admission_data.py
│   ├── calculate_risk_level.py
│   ├── detect_data_conflicts.py
│   └── generate_report.py
├── templates/
│   ├── university_analysis.md
│   ├── major_group_analysis.md
│   ├── shortlist_report.md
│   └── final_application_table.md
└── tests/
    └── test_core.py
```

---

## 重要提醒

- 最终填报必须以本省教育考试院发布的当年招生计划、专业组代码、招生章程和正式填报系统为准。
- 新高考改革省份不要机械套用旧高考理科/文科数据。
- 院校最低位次不等于热门专业位次。
- 专业组最低位次不等于组内所有专业都能录取。
- 色弱、色盲、视力等限制要看院校章程原文，不要只靠经验判断。
- 数据不足时，宁可说“不确定”，也不要编一个数字。

## 许可证

本项目采用 MIT 许可证。你可以自由使用、修改、分发和二次开发，详见 `LICENSE`。

