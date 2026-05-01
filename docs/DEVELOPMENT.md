# 后端开发指南（DEVELOPMENT）

> 一站式开发文档，对齐 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml)。
> 定位：课程 demo，单进程、无并发要求、本机 docker-compose 一键起。
> 一切以 “够用、能跑、好联调” 为准，不做企业级抽象。

---

## 1. 技术栈

| 模块 | 选型 | 说明 |
| --- | --- | --- |
| 语言 | Python 3.11 | 与 FastAPI 推荐版本一致 |
| Web 框架 | FastAPI + Uvicorn | 自动出 `/docs` Swagger，方便联调 |
| ORM | SQLAlchemy 2.x | **不引入 Alembic**，启动时 `Base.metadata.create_all()` |
| 数据库 | MySQL 8 | 驱动 `PyMySQL`，连接串 `mysql+pymysql://...` |
| 鉴权 | JWT | `python-jose` + `passlib[bcrypt]` |
| 校验 | Pydantic v2 | 与 FastAPI 内置一致 |
| LLM | OpenAI 官方 SDK | 模型 `gpt-4o-mini`，未配置 KEY 时返回 `code=5000` |
| 部署 | docker-compose | `app` + `mysql` 两个服务 |
| 测试 | Swagger + cURL 手测 | 不强制 pytest，需要时再加 |

`requirements.txt` 建议：

```text
fastapi==0.115.*
uvicorn[standard]==0.30.*
sqlalchemy==2.0.*
pymysql==1.1.*
pydantic==2.*
pydantic-settings==2.*
python-jose[cryptography]==3.3.*
passlib[bcrypt]==1.7.*
python-multipart==0.0.*
openai==1.*
python-dotenv==1.*
```

---

## 2. 扁平目录结构

```text
backend/
  app/
    main.py            # FastAPI 入口、CORS、注册全部 router、启动时 create_all + load_seeds
    config.py          # 一个 Settings 类读 .env
    database.py        # engine / SessionLocal / Base / get_db
    security.py        # JWT 编解码 + 密码哈希
    deps.py            # get_current_user
    response.py        # success(data) + BizException + 全局异常 handler
    models.py          # 所有 ORM 模型（8 张表）写在一个文件
    schemas.py         # 所有 Pydantic schema 写在一个文件
    llm.py             # OpenAI 薄封装：extract_requirements / extract_inventory_delta
    recommend.py       # 推荐排序与对话状态机的纯函数
    routers/
      users.py         # /api/user/*
      home.py          # /api/home/overview
      inventory.py     # /api/inventory/*
      recommend_api.py # /api/recommend/*
      recipes.py       # /api/recipe/*
      favorites.py     # /api/favorite/*
      history.py       # /api/history/*
      shopping.py      # /api/shopping-list/*
    seed_data/
      recipes.json     # 50~100 道种子菜谱
      load.py          # python -m app.seed_data.load 即可导入
  requirements.txt
  Dockerfile
  .env.example
docker-compose.yml
```

设计取舍：

- 删除 `core/` `db/` `services/` 三个子目录，相关代码上提到 `app/` 一级
- `models.py` `schemas.py` 单文件即可，不按业务再拆
- 路由统一在 `routers/` 下，**不分 `v1/`**
- 不建 `alembic/`，不建独立 `tests/`
- 业务逻辑直接写在 router 里，简单接口不再额外抽 service

---

## 3. 环境变量与启动

### 3.1 `.env.example`

```dotenv
DATABASE_URL=mysql+pymysql://app:app@mysql:3306/recipe?charset=utf8mb4
JWT_SECRET=change-me
JWT_EXPIRES_IN=7200
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
APP_PORT=8080
```

> `OPENAI_API_KEY` 留空也能跑，只是 `recommend/by-dialogue` 和 `inventory/dialogue-update` 会返回 `code=5000`。

### 3.2 `docker-compose.yml`（设计草案）

```yaml
services:
  mysql:
    image: mysql:8
    environment:
      MYSQL_ROOT_PASSWORD: root
      MYSQL_DATABASE: recipe
      MYSQL_USER: app
      MYSQL_PASSWORD: app
    ports: ["3306:3306"]
    volumes: ["mysql_data:/var/lib/mysql"]
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-papp"]
      interval: 5s
      retries: 20
  app:
    build: ./backend
    env_file: ./backend/.env
    ports: ["8080:8080"]
    depends_on:
      mysql: { condition: service_healthy }
volumes:
  mysql_data:
```

### 3.3 启动流程

```bash
cp backend/.env.example backend/.env   # 改 OPENAI_API_KEY
docker compose up -d                   # 起 mysql + app
# 容器内 main.py 自动 create_all + 首启自动 load 种子
# 访问 http://localhost:8080/docs 查 Swagger
```

无需 `alembic upgrade`，无需手动建表。
表结构变更 → 改 `models.py` → **drop database 后重启**（demo 阶段允许）。

```bash
docker compose exec mysql mysql -uroot -proot -e 'drop database recipe; create database recipe;'
docker compose restart app
```

---

## 4. 统一响应与鉴权约定

### 4.1 响应包格式

所有接口必须返回：

```json
{ "code": 0, "message": "ok", "data": { /* ... */ } }
```

- 成功：`code=0`
- 删除 / 无返回：`data=null`
- 业务错误：见 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml) 的 `x-error-codes`

### 4.2 实现约定（`app/response.py`）

```python
def success(data=None) -> dict: ...
class BizException(Exception):
    def __init__(self, code: int, message: str): ...

# main.py 注册
@app.exception_handler(BizException)
async def biz_handler(...): ...
@app.exception_handler(RequestValidationError)
async def validation_handler(...):  # -> code=4000

@app.exception_handler(StarletteHTTPException)
async def http_handler(...):        # 401 -> code=4010, 404 -> code=4040

@app.exception_handler(Exception)
async def fallback_handler(...):    # -> code=5001
```

### 4.3 鉴权

- header：`Authorization: Bearer <token>`
- `app/deps.py` 提供 `get_current_user(db, token)` 依赖
- 仅 `/api/user/register` `/api/user/login` 不挂 `Depends(get_current_user)`
- token 载荷：`{ "sub": user_id, "exp": ... }`

---

## 5. 推荐算法（简化版）

只保留契约 `x-recommendation-ranking` 的 3 个核心因子，其他放进未来扩展。

### 5.1 库存匹配率（按数量加权）

```
match_rate = sum(min(have_qty, need_qty) for ing in recipe) / sum(need_qty for ing in recipe)
```

- 实现细节：`have_qty` 取自用户 `Inventory` 中**单位一致**的同名食材；单位不一致的视为 `0`，记入 `missing_ingredients`
- demo 阶段不做单位换算（如 `g` ↔ `kg`）

### 5.2 综合评分

| 因子 | 权重 | 取值 |
| --- | --- | --- |
| `match_rate` | 0.6 | `[0, 1]` |
| `expiring_boost` | 0.25 | 用到 7 天内将过期的食材记 1，否则 0 |
| `preference_match` | 0.15 | `recipe.cuisine_type ∈ user.preferred_cuisines` 记 1，否则 0 |

```python
score = 0.6 * match_rate + 0.25 * expiring_boost + 0.15 * preference_match
```

### 5.3 输出字段映射（对齐契约 `RecommendationItem`）

- `match_rate` → 公式结果
- `missing_ingredients` → `need_qty - have_qty > 0` 的食材
- `reason` → demo 用模板拼字符串：
  `"匹配率 {match_rate:.0%}，使用了你即将过期的 {ing_name}"`
  （不调 LLM 生成，保持响应快、稳定）

### 5.4 提供者

`app/recommend.py` 暴露纯函数：

```python
def score_recipe(recipe, inventory, user) -> RecommendationItem: ...
def recommend_by_inventory(db, user, *, limit=10, only_in_stock=False, prioritize_expiring=True) -> list[RecommendationItem]: ...
```

---

## 6. LLM 集成（`app/llm.py`）

仅 2 个能力，全部走 OpenAI Chat Completions + `response_format={"type":"json_object"}`：

```python
def extract_requirements(user_text: str, collected: dict) -> dict:
    """对话推荐用：把用户消息合并到已收集槽位，返回新槽位 dict。
    返回示例：{ "cuisine":"川菜", "flavor":"辣", "servings":2, "max_time":30, "diet_goal":null, "scene_tags":["快手菜"] }
    """

def extract_inventory_delta(text: str) -> list[dict]:
    """对话式库存更新用：返回 [{ingredient_name, delta_quantity, unit}]。"""
```

### 6.1 Prompt 模板（中文）

`extract_requirements`：

```
你是中文厨房助手，需要把用户的最新消息合并进已收集的需求槽位中，输出 JSON。
【已收集槽位】{collected_json}
【用户最新消息】{user_text}
【输出 JSON 字段】
- cuisine: string|null  （如 川菜 / 粤菜 / 西餐）
- flavor: string|null   （如 清淡 / 辣 / 重口）
- servings: int|null
- max_time: int|null    （单位：分钟）
- diet_goal: string|null（减脂 / 高蛋白 / 清淡 / 无）
- scene_tags: string[]  （一人食 / 减脂餐 / 快手菜 / 家庭晚餐）
只输出 JSON，不要解释。
```

`extract_inventory_delta`：

```
解析用户描述的食材变更，输出数组 JSON。正数表示增加，负数表示扣减。
单位用中文（个、克、袋、瓶、毫升、斤）。
【用户消息】{text}
输出 JSON 格式：
[{"ingredient_name":"鸡蛋","delta_quantity":-2,"unit":"个"}]
不要解释，只输出 JSON 数组。
```

### 6.2 调用与降级

```python
def _client() -> OpenAI:
    if not settings.OPENAI_API_KEY:
        raise BizException(5000, "LLM service unavailable")
    return OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)
```

任何 SDK 异常 → 统一抛 `BizException(5000, "LLM service unavailable")`，对应契约错误码。

---

## 7. 对话推荐状态机（内存版）

无并发要求，**直接用 `dict[str, DialogueState]` 全局变量**保存会话，不建表。

```python
# app/routers/recommend_api.py
_SESSIONS: dict[str, dict] = {}   # session_id -> { user_id, collected, history }
```

```mermaid
stateDiagram-v2
  [*] --> clarifying
  clarifying --> clarifying: 槽位仍不全 / LLM 仍在追问
  clarifying --> result: cuisine + servings + max_time 至少齐 2 个
  result --> [*]
```

流程：

1. 首轮 `session_id` 传 `null` → 服务端 `uuid4()` 生成新会话
2. 调 `extract_requirements` 合并槽位
3. 关键槽位（`cuisine` / `servings` / `max_time` / `flavor` / `diet_goal`）至少凑齐 2 个 → `stage=result`，否则 `stage=clarifying` 并返回 `suggested_questions`（写死 4 个常见追问）
4. `stage=result` 时调 `recommend_by_inventory(filters)` 出 `recommendations`，**不再让 LLM 生成菜**

> 进程重启会清空会话，对 demo 可接受。客户端拿到任意 `session_id` 都可以续聊；找不到时按首轮处理。

---

## 8. 库存扣减事务（`/api/history/add`）

契约要求：库存不足时整体失败，不部分扣减。

实现要点：

```python
with db.begin():                 # 单事务
    recipe = db.get(Recipe, req.recipe_id) or raise BizException(4040,"recipe not found")
    plan = build_deduct_plan(recipe, user_inventory, req.adjustments)
    for p in plan:
        if p.before < p.use:
            raise BizException(4000, f"库存不足: {p.ingredient_name}")
    for p in plan:
        p.inventory.quantity = p.before - p.use
    history = CookingHistory(... inventory_updates_json=plan_to_json(plan) ...)
    db.add(history)
```

返回 `HistoryCreateData.inventory_updates`，与契约对齐。

---

## 9. 种子菜谱

### 9.1 `seed_data/recipes.json` 格式

每条记录字段对齐契约 `RecipeDetail`，外加 `default_servings`：

```json
{
  "recipe_name": "番茄炒蛋",
  "cuisine_type": "家常菜",
  "flavor_type": "清淡",
  "image_url": null,
  "cooking_time": 10,
  "difficulty_level": "简单",
  "scene_tags": ["快手菜", "一人食"],
  "default_servings": 2,
  "ingredient_list": [
    {"name": "鸡蛋", "quantity": 3, "unit": "个"},
    {"name": "番茄", "quantity": 2, "unit": "个"},
    {"name": "盐",   "quantity": 2, "unit": "克"}
  ],
  "cooking_steps": [
    {"step": 1, "description": "鸡蛋打散加少许盐"},
    {"step": 2, "description": "番茄切块下锅炒出汁"},
    {"step": 3, "description": "倒入蛋液翻炒均匀出锅"}
  ],
  "nutrition_info": null
}
```

### 9.2 导入脚本

`seed_data/load.py`：

- `if recipes 表非空: return`（幂等）
- 否则按 JSON 全量插入 `Recipe` + `RecipeIngredient` + `RecipeStep`
- 应用启动时由 `main.py` 调用一次

```bash
# 也可手动触发
docker compose exec app python -m app.seed_data.load
```

---

## 10. 契约待确认

实现过程中如发现需要回改 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml)，先在本节登记，等讨论后统一修改。

| 编号 | 描述 | 状态 |
| --- | --- | --- |
| —    | （暂无）| —    |

---

## 11. 参考链接

- 契约文档：[API契约文档_MVP.yaml](../API契约文档_MVP.yaml)
- 数据库设计：[DATABASE.md](DATABASE.md)
- 客户端联调：[CLIENT_INTEGRATION.md](CLIENT_INTEGRATION.md)
- 里程碑：[MILESTONES.md](MILESTONES.md)
