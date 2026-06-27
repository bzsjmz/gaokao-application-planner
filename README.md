# gaokao-application-planner

> 这是一个由 AI 辅助生成和维护的高考志愿分析 Skill。  
> 项目结构、规则整理、脚本实现、测试和文档编写过程中使用了 OpenAI Codex，特此鸣谢。

`gaokao-application-planner` 是一个面向中国大陆普通高考本科志愿填报场景的 Agent Skill。它帮助 Agent 按照考生省份、年份、选科、分数/位次、专业偏好、地区偏好、学费预算、体检限制等信息，进行院校、院校专业组和专业层面的筛选，并输出“冲、稳、保”分析建议。

这个项目不是官方志愿填报系统，也不承诺录取概率。它的目标是让 AI 在做高考志愿分析时更稳：先问清信息，再查数据，再筛专业组，最后给排序，避免只看学校最低投档线就乱推荐。

[安装](#安装) · [最简单的用法](#最简单的用法) · [适合什么场景](#适合什么场景) · [进阶用法](#进阶用法) · [测试](#测试) · [许可证](#许可证)

---

## 安装

### 放到 Codex Skills 目录

```bash
git clone https://github.com/bzsjmz/gaokao-application-planner ~/.codex/skills/gaokao-application-planner
```

Windows PowerShell：

```powershell
git clone https://github.com/bzsjmz/gaokao-application-planner $env:USERPROFILE\.codex\skills\gaokao-application-planner
```

装好后，直接在对话里说“使用 gaokao-application-planner”即可。

### 作为普通提示词使用

如果你的运行环境不支持自动加载 Skill，也可以把 `SKILL.md` 的内容交给 Agent，让它按里面的规则分析。

---

## 最简单的用法

你不需要一上来就手动改配置文件。更自然的方式是：直接让 Agent 先帮你整理考生信息档案。

### 1. 先建档

```text
请使用 gaokao-application-planner 帮我做高考志愿分析。
先不要急着推荐学校，请先帮我整理考生信息档案，
并告诉我还缺哪些会影响判断的关键信息。
```

如果你已经知道部分条件，可以一起告诉 Agent：

```text
请使用 gaokao-application-planner。
考生是某省 202X 年高考，本科批，选科和位次我稍后补充。
大方向偏工科，不考虑明显不适合自己的专业方向。
希望优先看公办本科，学费不要太高。
请先帮我整理考生档案，并列出下一步需要补充的数据。
```

### 2. 已有目标学校时

```text
请使用 gaokao-application-planner 分析我列出的几个目标院校和专业组。
我会提供学校名单、专业组、目标专业和近年录取数据。
请重点检查：
1. 近三年位次趋势；
2. 专业组内调剂风险；
3. 体检限制；
4. 学费、校区、特殊招生类型；
5. 最后按冲、稳、保给排序。
```

### 3. 没有目标学校时

```text
请使用 gaokao-application-planner。
我还没有明确目标院校，请先根据我的省份、选科、分数/位次、
专业偏好、地区偏好和预算，帮我筛一个候选池。
不要只看学校最低投档线，要进一步检查我实际能不能报对应专业组和专业。
```

### 4. 数据不够时

```text
请使用 gaokao-application-planner。
我现在只有学校名单，还没查到专业录取位次。
请先告诉我哪些数据必须补，哪些结论现在只能粗判。
不要编录取概率。
```

---

## 适合什么场景

- 已经有几个意向院校，想判断能不能报、属于冲还是稳。
- 只有分数和位次，想先筛一批候选学校、专业组和专业。
- 想按“位次优先”而不是只按分数分析近三年录取趋势。
- 想检查专业组内调剂风险：有没有不接受的专业、体检受限专业、高收费专业、异地校区或联合培养。
- 想把志愿方案整理成可复制到志愿草表里的排序。
- 想让 Agent 在数据不足时明确说“不确定”，而不是编一个看起来很准的结论。

不适合以下任务：

- 替代省教育考试院正式填报系统。
- 在没有任何来源数据时生成“必中方案”。
- 用单一年份数据给出绝对录取概率。
- 自动爬取所有省份和学校的实时数据。本仓库脚本只处理本地已保存的数据。

---

## 进阶用法

普通用户直接和 Agent 对话即可。下面这些文件和命令主要给想要长期维护数据、跑本地校验或二次开发的人使用。

### 考生档案

`config/student_profile.yaml` 是结构化考生档案。Agent 可以根据你的对话帮你维护它，也可以由你手动编辑。

仓库默认档案全部留空，不包含任何真实考生信息：

```yaml
exam:
  year: null
  province: null
  score: null
  rank: null
  batch: null
  subject_type: null
  selected_subjects: []

preferences:
  preferred_majors: []
  rejected_majors: []
  preferred_cities: []

constraints:
  tuition_budget_per_year: null
  physical_exam_restrictions: []
```

### 录取数据

录取记录可以参考 `data/examples/admission_records.sample.json`。仓库里的示例全部是虚构数据，只用于演示结构。

核心字段示例：

```json
{
  "university": "示例大学A",
  "group": "示例专业组01",
  "major": "示例专业A",
  "admission_type": "普通类",
  "campus": "示例校区",
  "tuition": 12345,
  "city": "示例市A",
  "requirements": {
    "subjects": ["科目A", "科目B"],
    "physical_exam": ["体检限制示例"]
  },
  "history": [
    {
      "year": 2099,
      "score": 500,
      "rank": 100000,
      "enrollment_plan": 50,
      "data_level": "major",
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

### 本地脚本

这些脚本只处理本地数据，不访问网络。

校验录取数据：

```bash
python scripts/validate_admission_data.py --schema schemas/admission_record.schema.json --input data/examples/admission_records.sample.json
```

规范化位次数据：

```bash
python scripts/normalize_rank_data.py --input data/examples/admission_records.sample.json --output reports/normalized.json
```

计算风险等级：

```bash
python scripts/calculate_risk_level.py --profile config/student_profile.yaml --records data/examples/admission_records.sample.json
```

检测数据冲突：

```bash
python scripts/detect_data_conflicts.py --records data/examples/admission_records.sample.json
```

生成 Markdown 报告：

```bash
python scripts/generate_report.py --profile config/student_profile.yaml --records data/examples/admission_records.sample.json --output reports/shortlist.md
```

---

## 仓库结构

```text
gaokao-application-planner/
├── SKILL.md
├── README.md
├── LICENSE
├── config/
├── data/
├── evals/
├── schemas/
├── scripts/
├── templates/
└── tests/
```

---

## 测试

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

## 重要提醒

- 最终填报必须以本省教育考试院发布的当年招生计划、专业组代码、招生章程和正式填报系统为准。
- 新高考改革省份不要机械套用旧高考理科/文科数据。
- 院校最低位次不等于热门专业位次。
- 专业组最低位次不等于组内所有专业都能录取。
- 色觉、视力、身高、单科成绩、语种等限制要看院校章程原文，不要只靠经验判断。
- 数据不足时，宁可说“不确定”，也不要编一个数字。

## 许可证

本项目采用 MIT 许可证。你可以自由使用、修改、分发和二次开发，详见 `LICENSE`。
