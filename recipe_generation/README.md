# 菜谱批量生成（LLM）

本目录与 `backend/`、`frontend/` 部署物分离，仅用于**离线**调用大模型生成符合种子加载器格式的 JSON。生成结果写入 `out/`（已加入仓库根 `.gitignore`，勿提交密钥与大批量生成物）。

## 数据契约（与 `load_seed_data` 一致）

根结构为 **JSON 数组**，每项一道菜。字段与 [backend/app/seed_data/load.py](../backend/app/seed_data/load.py) 读取逻辑一致，并受 [backend/app/models.py](../backend/app/models.py) 列长度限制：

| 字段 | 必填 | 约束 |
|------|------|------|
| `recipe_name` | 是 | 最多 **64** 字符（UTF-8 下按字符计） |
| `cuisine_type` | 是 | 最多 **16** 字符，宜短（如 `家常菜`、`川菜`） |
| `flavor_type` | 是 | 最多 **16** 字符 |
| `cooking_time` | 是 | 整数，单位：分钟 |
| `difficulty_level` | 是 | 仅允许：`简单`、`中等`、`困难` |
| `ingredient_list` | 是 | 数组；每项 `name`（≤64）、`quantity`（正数）、`unit`（≤16） |
| `cooking_steps` | 是 | 数组；每项 `step`（整数从 1 递增）、`description`（字符串） |
| `image_url` | 否 | `null` 或省略 |
| `scene_tags` | 否 | 字符串数组，可省略 |
| `default_servings` | 否 | 整数，默认 `2` |
| `nutrition_info` | 否 | 任意 JSON 对象，可省略 |

不要写入 `recipe_id`（入库时由数据库生成）。

## 环境变量

脚本会加载 **仓库内** [backend/.env](../backend/.env)（该文件已在 `.gitignore` 中，不会提交）。需包含与后端一致的变量：

- `OPENAI_API_KEY`（必填）
- `OPENAI_BASE_URL`（可选，默认与后端一致）
- `OPENAI_MODEL`（可选，默认与后端一致）

## 安装与运行

```bash
cd recipe_generation
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**模式 A**：自备菜名列表（默认需 **50** 行非空菜名），例如复制 `dish_names.example.txt` 为 `dish_names.txt` 后编辑：

```bash
python generate_recipes.py --names dish_names.txt
```

**模式 B**：不传 `--names`，脚本先请求模型生成 50 个菜名，再按批生成完整菜谱：

```bash
python generate_recipes.py --auto-names
```

常用参数：

| 参数 | 说明 |
|------|------|
| `--env` | `.env` 路径，默认指向仓库 `backend/.env` |
| `--out` | 输出 JSON 路径，默认 `out/recipes_generated.json` |
| `--batch-size` | 每批完整菜谱条数，默认 `10` |
| `--count` | 总菜谱数，默认 `50` |
| `--temperature` | 采样温度，默认 `0.4` |

## 输出与失败文件

- 成功：`out/recipes_generated.json`（UTF-8，缩进 2）
- 某批解析/校验失败：`out/failed_batch_<n>.json`（含原始模型文本与错误信息），可修正后重跑该批（或整脚本重跑）

## 合并到主种子与灌库注意

人工审阅 `out/recipes_generated.json` 后，可**手动**合并进 [backend/app/seed_data/recipes.json](../backend/app/seed_data/recipes.json)。

注意：`load_seed_data` 在数据库中**已存在任意一条菜谱**时会**跳过整个种子文件**，不会增量插入。若要在已有库上替换菜谱数据，需自行清空相关表或使用新数据库文件后再启动后端。

## 合规提示

生成内容仅供内部联调与产品迭代，发布前请做事实与食安相关的人工审核。
