# 后端里程碑（MILESTONES）

> 5 个里程碑，总工时约 **5 人日**，对齐 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml) 与 [DEVELOPMENT.md](DEVELOPMENT.md)。
> 每个里程碑结束都应**至少能在 Swagger 自测通过**。

---

## 全景

```mermaid
gantt
  title 后端 MVP 里程碑（约 5 人日）
  dateFormat  YYYY-MM-DD
  axisFormat  %m-%d
  section 基建
  M1 基建 + 用户        :m1, 2026-05-02, 1d
  section 业务核心
  M2 库存 + 菜谱 + 种子 :m2, after m1, 1d
  M3 推荐 + 首页 + 历史 :m3, after m2, 2d
  section 智能能力
  M4 LLM 对话           :m4, after m3, 1d
  section 收尾
  M5 购物清单 + 联调    :m5, after m4, 1d
```

| 编号 | 名称 | 估时 | 关键输出 |
| --- | --- | --- | --- |
| M1 | 基建 + 用户 | 1d | 可注册/登录/拿 profile |
| M2 | 库存 + 菜谱 + 种子 | 1d | 库存 CRUD、菜谱搜索/详情、种子可导 |
| M3 | 推荐 + 首页 + 历史 | 1.5d | 基于库存推荐、首页聚合、做完菜扣库存 |
| M4 | LLM 对话 | 1d | 对话推荐、对话式库存更新、降级 5000 |
| M5 | 购物清单 + 联调 | 0.5d | 购物清单 CRUD + 生成 + 整体走查 |

---

## M1 基建 + 用户（1d）

**目标**：跑起来一个空架子，能完成注册登录。

任务：

- [ ] 初始化 `backend/` 目录结构（见 [DEVELOPMENT.md §2](DEVELOPMENT.md#2-扁平目录结构)）
- [ ] `requirements.txt` + `Dockerfile` + `docker-compose.yml`（app + mysql）
- [ ] `app/config.py`：`Settings` 读 `.env`
- [ ] `app/database.py`：`engine` / `SessionLocal` / `Base` / `get_db`
- [ ] `app/response.py`：`success` / `BizException` / 全局异常 handler
- [ ] `app/security.py`：JWT 编解码 + bcrypt 哈希
- [ ] `app/deps.py`：`get_current_user`
- [ ] `app/main.py`：注册 CORS、所有 router、启动时 `Base.metadata.create_all()`
- [ ] `app/models.py` & `app/schemas.py`：先建 `User` 表与 schema
- [ ] `app/routers/users.py`：实现 3 个接口
  - `POST /api/user/register`
  - `POST /api/user/login`
  - `GET /api/user/profile`
  - `PUT /api/user/profile`

**验收**：

- `docker compose up -d` 后可访问 `http://localhost:8080/docs`
- Swagger 上能完成 register → login → 拿 token → GET profile
- 错误响应严格符合 `{code, message, data}` 包

---

## M2 库存 + 菜谱 + 种子（1d）

**目标**：库存能管理，菜谱能查询，种子菜谱进库。

任务：

- [ ] `models.py` 增加 `Inventory` `Recipe` `RecipeIngredient` `RecipeStep`
- [ ] `schemas.py` 对齐契约 `InventoryItem` / `RecipeSummary` / `RecipeDetail`
- [ ] `app/routers/inventory.py`：
  - `GET /api/inventory`（含 `category` / `status` / `keyword` / 分页）
  - `POST /api/inventory/add`
  - `PUT /api/inventory/update/{inventory_id}`
  - `DELETE /api/inventory/delete/{inventory_id}`
  - `Inventory.status` 计算函数（见 [DATABASE.md §4](DATABASE.md#4-计算字段inventorystatus)）
- [ ] `app/routers/recipes.py`：
  - `GET /api/recipe/search`
  - `GET /api/recipe/{recipe_id}`（带 `is_favorite` 字段；M3 之前可恒返回 false）
- [ ] `app/seed_data/recipes.json`：手工整理 50~100 道菜（最少 20 道也可先跑）
- [ ] `app/seed_data/load.py`：表为空时全量导入；幂等
- [ ] `main.py` 启动时调一次 `load.run()`

**验收**：

- 添加 3 条库存后 `GET /api/inventory` 返回正确分页 + `status` 计算正确
- `GET /api/recipe/search?keyword=蛋` 能命中种子菜
- `GET /api/recipe/{id}` 详情包含 `ingredient_list` `cooking_steps`

---

## M3 推荐 + 首页 + 历史（1.5d）

**目标**：核心闭环——能推荐、能收藏、做完菜扣库存。

任务：

- [ ] `app/recommend.py`：
  - `score_recipe(recipe, inventory, user)`（公式见 [DEVELOPMENT.md §5](DEVELOPMENT.md#5-推荐算法简化版)）
  - `recommend_by_inventory(db, user, **filters)` 返回 `RecommendationItem[]`
- [ ] `app/routers/recommend_api.py`：
  - `POST /api/recommend/by-inventory`
  - `POST /api/recommend/meal-combo`（demo 简化：拼 1 主菜 + 1 配菜，按总分挑前 N 个组合）
- [ ] `app/routers/home.py`：
  - `GET /api/home/overview` 一次返回 4 段：库存摘要 + 今日推荐 + 快过期推荐 + 个性化推荐
- [ ] `models.py` 增加 `Favorite` `CookingHistory`
- [ ] `app/routers/favorites.py`：
  - `POST /api/favorite/add`
  - `DELETE /api/favorite/remove/{favorite_id}`（兼容传 `recipe_id`）
  - `GET /api/favorite/list`
- [ ] `app/routers/history.py`：
  - `POST /api/history/add`：**单事务**完成校验 → 扣库存 → 写历史（见 [DEVELOPMENT.md §8](DEVELOPMENT.md#8-库存扣减事务apihistoryadd)）
  - `GET /api/history/list`
- [ ] `recipes.py` 的 `is_favorite` 字段接通

**验收**：

- 加 8 个鸡蛋 + 2 个番茄 → `recommend/by-inventory` 第 1 条是“番茄炒蛋”，`match_rate=1.0`
- 调 `history/add` 后再查库存：鸡蛋数量减少；`history/list` 可查到记录
- 故意把鸡蛋扣到不够 → `history/add` 返回 `code=4000` 且**库存未变**

---

## M4 LLM 对话（1d）

**目标**：把两个 LLM 接口接通，未配置 KEY 时优雅降级。

任务：

- [ ] `app/llm.py`：
  - `extract_requirements(text, collected) -> dict`
  - `extract_inventory_delta(text) -> list[dict]`
  - `OPENAI_API_KEY` 为空 / 调用异常 → `raise BizException(5000, "LLM service unavailable")`
- [ ] `recommend_api.py` 增加：
  - `POST /api/recommend/by-dialogue`
  - 内存字典 `_SESSIONS` 维护 `session_id -> { user_id, collected, history }`
  - 状态机（见 [DEVELOPMENT.md §7](DEVELOPMENT.md#7-对话推荐状态机内存版)）
- [ ] `app/routers/inventory.py` 增加：
  - `POST /api/inventory/dialogue-update`
  - 调 `extract_inventory_delta` → 按 `ingredient_name` 匹配同名同单位库存项 → 应用 delta；找不到的视为新增

**验收**：

- 对话 1 轮 “今晚吃什么” → `stage=clarifying`
- 对话 2 轮 补全菜系 + 人数 + 时间 → `stage=result` + 推荐列表
- “我刚用了 2 个鸡蛋” → 鸡蛋数量减 2，返回 `delta_quantity:-2`
- 把 `OPENAI_API_KEY` 清空重启 → 上述 2 个接口返回 `code=5000`，其他接口照常工作

---

## M5 购物清单 + 联调（0.5d）

**目标**：补完最后一块业务，做整体走查。

任务：

- [ ] `models.py` 增加 `ShoppingItem`
- [ ] `app/routers/shopping.py`：
  - `GET /api/shopping-list`（分页）
  - `POST /api/shopping-list`（添加单项）
  - `POST /api/shopping-list/generate`（按 `recipe_id` / `combo_recipe_ids` 算缺料；`merge_existing=true` 时合并同名同单位）
  - `PUT /api/shopping-list/{item_id}`（改 `quantity` / `checked`）
  - `DELETE /api/shopping-list/{item_id}`
- [ ] 跑一遍契约里的 `x-contract-tests` TC1~TC5（手测即可）
- [ ] 导出一份 Postman / Bruno 集合给客户端同学
- [ ] 更新 [DEVELOPMENT.md §10](DEVELOPMENT.md#10-契约待确认) 的“契约待确认”表

**验收**：

- 详情页拿到的 `missing_ingredients` 调 `shopping-list/generate` 后，购物清单出现对应条目
- TC1~TC5 全过

---

## 风险与备用方案

| 风险 | 缓解 |
| --- | --- |
| OpenAI 调用失败率高 / 慢 | M4 阶段先用 mock 返回固定 JSON 跑通流程，再接真实模型 |
| 种子菜谱整理慢 | 先用 5~10 道核心菜跑通 M2/M3，菜谱条目可与项目并行扩展 |
| 客户端联调发现契约缺字段 | 在 [DEVELOPMENT.md §10](DEVELOPMENT.md#10-契约待确认) 登记；改契约 yaml 必须先双方对齐 |
| 库存扣减事务出问题 | M3 加最少 2 条 cURL 自测：库存够 / 库存不够各 1 次 |
