# data 目录说明

这个目录用于存放本地录取数据和用户自己整理的资料。

建议结构：

```text
data/
├── examples/
│   └── admission_records.sample.json
└── local/
    ├── admission_records.json
    ├── source_notes.md
    └── raw/
```

`data/local/` 已写入 `.gitignore`，适合放真实考生资料、下载页面、临时表格和未公开数据。

请注意：

- 不要把没有核验的示例数据当真实志愿结论。
- 保存来源标题、链接、年份和访问日期。
- 院校、专业组、专业三个层级的数据要分开写。
- 国家专项、地方专项、中外合作、联合培养、较高收费、异地校区等特殊类型不要混入普通类。

